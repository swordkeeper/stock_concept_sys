# 架构说明

## 1. 总体结构

```text
┌─────────────────────────── frontend/ (Vite + React + TS) ───────────────────────────┐
│ pages/ConceptBoard → hooks/useConceptSources → api/concepts → api/client (/api/v1)   │
│ components/ConceptColumn、ConceptPill、types/concept、styles/concept-board.css         │
│ （保留原有 pages/Dashboard → hooks/useQuotes → api/stocks → components/StockCard）     │
└──────────────────────────────────────┬───────────────────────────────────────────────┘
                                       │ Vite dev proxy: /api → http://localhost:8000
┌──────────────────────────────────────▼───────────────────────────────────────────────┐
│ backend/ (FastAPI)                                                                    │
│ api/v1/routes/concepts.py → services/concept_service.py → storage/file_store.py       │
│     schemas/concept.py                                                                │
│ api/v1/routes/stocks.py → services/stock_service.py → data_sources/                   │
│     schemas/stock.py             core/config.py              base.py / mock_source.py  │
│ main.py：CORS、/api/v1 挂载、/health                                                  │
└──────────────────────────────────────────────────────────────────────────────────────┘
```

## 2. 后端分层

| 目录 | 职责 |
| --- | --- |
| `app/main.py` | 创建 FastAPI 应用，配置 CORS，挂载 `/api/v1` 与 `/health` |
| `app/core/config.py` | 环境变量与运行配置（pydantic-settings），读取 `.env` |
| `app/api/v1/router.py` | v1 路由汇总 |
| `app/api/v1/routes/` | 路由与参数解析，不写业务逻辑 |
| `app/schemas/` | Pydantic 请求/响应模型（`StockQuote`、`ConceptItem`、`ConceptSourceGroup`、`ConceptSourcesResponse`） |
| `app/services/` | 业务编排，屏蔽数据源细节（`StockService`、`ConceptService`、`concept_filter`） |
| `app/data_sources/` | 行情数据源接口 `MarketDataSource` 与示例实现 `MockMarketDataSource` |

**扩展方式**：接入真实行情时新增 `data_sources/xxx_source.py` 实现 `MarketDataSource`，在 `services/stock_service.py` 的工厂函数中替换即可，路由与前端无需改动。

### 现有接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/health` | 健康检查 |
| GET | `/api/v1/stocks/quotes` | 行情列表（当前为示例数据） |
| GET | `/api/v1/stocks/{symbol}/quote` | 单只股票行情，未知代码返回 404 |
| GET | `/api/v1/concepts/sources` | 按同花顺 / 通达信 / 开盘啦顺序返回三个数据源筛选后的概念列表（供概念关联网页使用） |

## 3. 数据存储（文件型数据库）

系统数据库位于 `backend/data/`，由 `app/storage/file_store.py` 中的 `FileStore` 统一读写（UTF-8 带 BOM，方便 Excel 直接打开；临时文件 + 替换的原子写入）。**板块数据按数据源分文件保存**，文件名带数据源标识（`{source_id}_sectors.csv`），不混在同一个文件里：

| 文件 | 类别 | 列 |
| --- | --- | --- |
| `data/data_sources.csv` | 数据源信息 | `id,name,category,position,status,source_url,description,last_fetched_at,last_count,last_error` |
| `data/stocks.csv` | 个股信息 | `symbol,name,market,source,updated_at`（预留，暂无数据） |
| `data/ths/ths_sectors.csv` | 同花顺板块信息 | `source,source_name,category,code,name,change_percent,total_volume,total_amount,net_inflow,up_count,down_count,avg_price,constituent_count,lead_stock_*,extras,fetched_at`（清洗后 348 条，原始 351 条） |
| `data/ths/ths_sectors_removed.csv` | 同花顺被删除概念 | 同上列结构（3 个概念：同花顺出海50、同花顺漂亮100、同花顺中特估100） |
| `data/tdx/tdx_sectors.csv` | 通达信板块信息 | 同上列结构（清洗后 265 条，原始 269 条） |
| `data/tdx/tdx_sectors_removed.csv` | 通达信被删除概念 | 同上列结构（4 个概念：通达信88、含H股、含B股、含GDR） |
| `data/kaipanla/kaipanla_sectors.csv` | 开盘啦/开盘红板块信息 | 同上列结构（清洗后 685 条，原始 717 条） |
| `data/kaipanla/kaipanla_sectors_removed.csv` | 开盘啦被删除概念 | 同上列结构（32 个地域类概念） |
| `data/ths/ths_concept_stocks.json` | 同花顺概念成分股 | 单个 JSON 文件：按概念保存股票代码、名称及抓取完成状态（已清洗 3 个概念） |
| `data/ths/ths_concept_stocks_removed.json` | 同花顺被删除映射 | 单个 JSON 文件：被移出的 3 个概念及成分股、213 只受影响股票及被删概念 |
| `data/tdx/tdx_concept_stocks.json` | 通达信概念映射 | 单个 JSON 文件：通达信概念 → 成分股、全部 A 股 → 所属概念双向映射（已清洗 4 个概念） |
| `data/tdx/tdx_concept_stocks_removed.json` | 通达信被删除映射 | 单个 JSON 文件：被移出的 4 个概念及成分股、366 只受影响股票及被删概念 |
| `data/kaipanla/kaipanla_concept_stocks.json` | 开盘啦概念映射 | 单个 JSON 文件：开盘啦概念 → 成分股、全部 A 股 → 所属概念双向映射（已清洗地域概念） |
| `data/kaipanla/kaipanla_concept_stocks_removed.json` | 开盘啦被删除映射 | 单个 JSON 文件：被删除的 32 个地域概念及成分股、4171 只受影响股票及被删概念 |
| `data/ths/ths_filters.json` | 同花顺筛选规则 | 用户可编辑的概念筛选规则文件，内置 3 条规则（删除 同花顺出海50、同花顺漂亮100、同花顺中特估100） |
| `data/tdx/tdx_filters.json` | 通达信筛选规则 | 用户可编辑的概念筛选规则文件，内置 4 条规则（删除 通达信88、含H股、含B股、含GDR） |
| `data/kaipanla/kaipanla_filters.json` | 开盘啦筛选规则 | 用户可编辑的概念筛选规则文件，内置 `region` 规则（删除 32 个地域概念） |

保存某数据源的板块数据时，会覆盖写入该数据源专属的 `{source_id}_sectors.csv` 文件，并回写 `data_sources.csv` 的状态、获取时间、条数与错误信息。

## 4. 板块数据源获取

统一入口：`app/data_sources/sector/`

| 文件 | 职责 |
| --- | --- |
| `base.py` | `SectorInfo` 统一板块模型（代码、名称、类别、涨跌幅、成交额、净流入、涨跌家数、领涨股、成分股数量等）与 `SectorDataSource` 抽象 |
| `ths.py` | 同花顺板块数据源：来源网页 **https://q.10jqka.com.cn/gn/**，解析首页 `div.category` 按字母/数字分组列出的全部 351 个概念板块 |
| `ths_stocks.py` | 同花顺概念成分股：从概念详情页 `https://q.10jqka.com.cn/gn/detail/code/{code}/` 读取 `clid`（概念指数代码），调用同花顺公开接口 `http://d.10jqka.com.cn/v2/blockrank/{index_code}/8/d{count}.js` 一次获取全部股票代码和名称 |
| `tdx.py` | 通达信概念板块数据源：通过通达信行情服务器 TCP 协议（默认端口 7709，免费无需登录）下载并解析 `block_gn.dat`，获取全部 269 个概念板块及成分股代码；同时提供协议客户端 `TdxHqClient` |
| `tdx_stocks.py` | 通达信全 A 股与概念映射：获取沪（`600/601/603/605/688/689`）、深（`000/001/002/003/300/301/302`）、北（`920`）全部 A 股（5587 只），与 `block_gn.dat` 成分股对齐，输出概念 → 成分股、股票 → 所属概念双向映射 |
| `kaipanla.py` | 开盘啦/开盘红概念板块与全 A 股映射：通过开盘啦 App 公开 HTTP 接口 `GetInterviewsByDateStock` 获取全市场 A 股清单、逐只调用 `GetConceptJXBKw23` 获取个股概念标签，反向聚合出全部概念及双向映射（无需登录、无需 Token） |
| `__init__.py` | `get_sector_sources()` 注册表，返回 `{source_id: source}` |

脚本（`backend/scripts/`）：

- `test_sector_sources.py`：依次测试三个数据源，输出成功/预留/失败与样例；`--save` 会保存成功获取的数据。
- `fetch_ths_sectors.py`：调用同花顺数据源并保存到 `data/ths/ths_sectors.csv`，同步更新 `data/data_sources.csv`。
- `fetch_ths_concept_stocks.py`：读取 `ths_sectors.csv` 中全部同花顺概念，逐个获取概念详情页 `clid` 并调用同花顺公开板块接口 `d.10jqka.com.cn/v2/blockrank/{index_code}/8/d{count}.js`，只取股票代码（字段 `5`）和名称（字段 `55`），保存为单个 JSON 文件 `data/ths/ths_concept_stocks.json`；支持并发 `--workers`、`--retries`、`--concept`、`--retry-incomplete` 等参数，无需登录。
- `fetch_tdx_sectors.py`：调用通达信数据源获取全部 269 个概念板块，保存到 `data/tdx/tdx_sectors.csv` 并更新 `data/data_sources.csv`；支持 `--no-save`。
- `fetch_tdx_concept_stocks.py`：一次性获取 `block_gn.dat` 全部概念成分股与沪/深/北全部 A 股名单，对齐后保存为 `data/tdx/tdx_concept_stocks.json`（概念 ↔ 股票双向映射）；支持 `--timeout`、`--retries`、`--output`、`--no-save`。
- `fetch_kaipanla_sectors.py`：调用开盘啦数据源获取全部 717 个概念板块（清洗前），保存到 `data/kaipanla/kaipanla_sectors.csv` 并更新 `data/data_sources.csv`；支持 `--timeout`、`--retries`、`--workers`、`--trade-date`、`--no-save`。
- `fetch_kaipanla_concept_stocks.py`：获取开盘啦全市场 A 股清单并逐只查询个股概念，反向聚合保存为 `data/kaipanla/kaipanla_concept_stocks.json`（概念 ↔ 股票双向映射）；支持 `--timeout`、`--retries`、`--workers`、`--trade-date`、`--output`、`--no-save`。
- `apply_concept_filters.py`：按 `data/{source}_filters.json` 规则文件执行概念筛选/清洗（同花顺/通达信/开盘啦通用），从主文件移除命中概念及其股票关联，并将被删内容合并另存 `data/{source}_sectors_removed.csv` 与 `data/{source}_concept_stocks_removed.json`；支持 `--source`、`--dry-run`。
- 筛选逻辑位于 `app/services/concept_filter.py`：规则匹配支持 `codes` / `names` / `name_contains` / `name_regex`（规则内、规则间均为 OR），负责读取规则、同步清洗 CSV 与映射 JSON、重算统计并合并被删文件。规则文件格式、执行流程、被删文件结构与扩展位置详见 [docs/CONCEPT_FILTER.md](CONCEPT_FILTER.md)。

实现要点（**接口地址、字段映射、解析细节与排查过程完整记录在 [backend/README.md](../backend/README.md) 的“同花顺数据源说明”“同花顺概念成分股”两节**）：

- 概念列表：同花顺板块数据来源网页固定为 `https://q.10jqka.com.cn/gn/`；页面 GBK 编码，使用 Python 标准库 `urllib` + `HTMLParser` 解析首页 `div.category` 内 `span.cate_letter` 分组（`A~E`、`F~J`、`K~O`、`P~T`、`U~Z`、`数字`）及 `div.cate_items` 下 `/gn/detail/code/{概念代码}/` 链接，单次请求获取全部 351 个概念板块（58+81+35+79+95+3），不抓取成分股；每个概念输出代码、名称、类别（`concept`）、扩展字段（所属字母分组 `group`、详情页地址 `detail_url`）；通过 `_is_challenge_page()` 识别 chameleon 校验页/登录跳转页并明确报错。详细 HTML 结构、解析与保存步骤见后端说明。
- 概念成分股：
  1. 从每个概念详情页 `https://q.10jqka.com.cn/gn/detail/code/{概念代码}/` 的隐藏字段 `id="clid"` 提取概念指数代码（如 `302035 → 885728`）；
  2. 调用同花顺公开接口 `http://d.10jqka.com.cn/v2/blockrank/{指数代码}/8/d15.js` 获取 `block.subcodeCount` 与概念名，再按 `ceil(总数/15)*15` 请求一次 `d{数量}.js`（如人工智能 `d1095.js`），总数 ≥3000 时合并 `a3000.js` + `d3000.js`；
  3. 只取 JSONP `items` 中的 `"5"`（股票代码）和 `"55"`（股票名称），忽略全部行情字段，按代码去重；
  4. 匿名详情页第 6 页起会被强制跳转登录页，因此不使用详情页逐页翻页；`blockrank` 接口无需登录，配合并发、HTTP/HTTPS 交替重试和 `--retry-incomplete` 续抓完成全量抓取；
  5. 原始输出 `data/ths/ths_concept_stocks.json`：351 个概念、64753 条概念-股票关系，351 个全部 `complete=true`，无空名称、无非法代码、无重复；
  6. 概念筛选/清洗：规则文件 `data/ths/ths_filters.json` 内置 3 条规则（`remove-ths-overseas50`、`remove-ths-beautiful100`、`remove-ths-zhongtegu100`），运行 `scripts/apply_concept_filters.py --source ths` 后移出 3 个概念（250 条关系、影响 213 只股票），主文件保留 348 个概念、64503 条关系；被删内容另存 `data/ths/ths_sectors_removed.csv` 与 `data/ths/ths_concept_stocks_removed.json`。

- 通达信概念板块与全 A 股映射（完整协议、字段与校验数据见 [backend/README.md](../backend/README.md) 的“通达信数据源说明”一节）：
  1. 通过通达信行情服务器 TCP 协议（默认端口 7709，免费、无需登录、仅标准库）先取 `block_gn.dat` 元信息再按 30000 字节分块下载；文件每板块固定 2800 字节代码区（最多 400 只、每只 7 字节），解析出 269 个概念板块、41447 条概念-股票关系；通达信概念无数字代码，以板块名作为 `code`；
  2. 使用新版证券列表协议（类型 `0x044d`，支持北交所）分页获取深圳（`market=0`）、上海（`market=1`）、北京（`market=2`）证券列表，按 A 股前缀筛选得到 5587 只 A 股（上证 2319、深证 2907、北证 361）；
  3. 将概念成分股代码与 A 股名单对齐（未匹配 0 个），输出 `tdx_concept_stocks.json`：`concepts` 为概念 → 成分股，`stocks` 为全部 A 股 → 所属概念（5398 只有概念，189 只无概念）；
  4. 概念筛选/清洗：规则文件 `data/tdx/tdx_filters.json` 内置 4 条规则（`remove-tdx88`、`remove-h-share`、`remove-b-share`、`remove-gdr`），运行 `scripts/apply_concept_filters.py --source tdx` 后移出 4 个概念（393 条关系、影响 366 只股票），主文件保留 265 个概念、41054 条关系（有概念 5380 只、无概念 207 只）；被删内容另存 `data/tdx/tdx_sectors_removed.csv` 与 `data/tdx/tdx_concept_stocks_removed.json`。

- 开盘啦/开盘红概念板块与全 A 股映射（完整接口参数、字段与校验数据见 [backend/README.md](../backend/README.md) 的“开盘啦/开盘红数据源说明”一节）：
  1. 通过开盘啦 App 公开 HTTP 接口（免费、无需登录、无需 Token，仅标准库）先调用 `GetInterviewsByDateStock`（`c=StockLineData`，`Type=2`，域名 `apphwshhq`）分页获取全市场 A 股清单，得到 5577 只（上证 2314、深证 2904、北证 359）；
  2. 逐只调用个股 F10 概念题材接口 `GetConceptJXBKw23`（`c=StockF10Basic`，域名 `apparticle`），返回该股全部概念标签（`CCode` 801xxx/803xxx、`CName`），16 线程并发全量约 20 秒；
  3. 反向聚合得到 717 个概念、90527 条概念-股票关系，输出 `kaipanla_concept_stocks.json`：`concepts` 为概念 → 成分股，`stocks` 为全部 A 股 → 所属概念（5576 只有概念，1 只无概念）；
  4. 概念筛选/清洗：规则文件 `data/kaipanla/kaipanla_filters.json` 内置 `region` 规则（官方地域板块 27 个 + 补充 5 个省/市/自贸区），运行 `scripts/apply_concept_filters.py` 后删除 32 个地域类概念（5969 条关系、影响 4171 只股票），清洗后保留 685 个概念、84558 条关系；被删内容另存 `kaipanla_sectors_removed.csv` 与 `kaipanla_concept_stocks_removed.json`。同花顺规则文件 `ths_filters.json` 已内置 3 条规则（删除 同花顺出海50、同花顺漂亮100、同花顺中特估100）；通达信规则文件 `tdx_filters.json` 已内置 4 条规则（删除 通达信88、含H股、含B股、含GDR）。

数据结构示例（`ths_sectors.csv` 前两行）：

```csv
source,source_name,category,code,name,change_percent,total_volume,total_amount,net_inflow,up_count,down_count,avg_price,constituent_count,lead_stock_name,lead_stock_symbol,lead_stock_price,lead_stock_change_percent,extras,fetched_at
ths,同花顺,concept,308614,阿尔茨海默概念,,,,,,,,,,,,,"{""group"": ""A~E"", ""detail_url"": ""http://q.10jqka.com.cn/gn/detail/code/308614/""}",2026-12-16T23:04:24+08:00
```

## 5. 前端分层

| 目录 | 职责 |
| --- | --- |
| `src/api/client.ts` | 统一 `fetch` 封装、错误处理、`/api/v1` 前缀 |
| `src/api/stocks.ts` | 行情接口函数 |
| `src/api/concepts.ts` | 概念列表接口函数（`/concepts/sources`） |
| `src/hooks/useQuotes.ts` | 行情加载与 loading / error 状态 |
| `src/hooks/useConceptSources.ts` | 三源筛选后概念加载与 loading / error 状态 |
| `src/components/` | 展示与交互组件（`StockCard`、`ConceptColumn`、`ConceptPill`） |
| `src/pages/` | 页面级组合（当前主页面 `ConceptBoard`，保留 `Dashboard`） |
| `src/types/` | 与后端响应对齐的 TypeScript 类型（`stock.ts`、`concept.ts`） |
| `src/styles/` | 全局与组件样式（`index.css`、`concept-board.css`） |

**概念关联网页**：`ConceptBoard` 页面展示同花顺 / 通达信 / 开盘啦三列筛选后概念（348 / 265 / 685），支持扁平气泡列内拖动排序、点击跨列手动生成三次贝塞尔曲线连线、线段悬停显示 `×` 标记并双击删除。目的、需求、设计思考、交互与验证详见 [docs/CONCEPT_BOARD.md](CONCEPT_BOARD.md)。

**开发代理**：`vite.config.ts` 将 `/api` 代理至 `http://localhost:8000`，生产环境可通过反向代理或环境变量配置后端地址。

## 6. AI 文档体系与本项目的关联

项目分为两个层面：

1. **运行时层**：`frontend/` 与 `backend/`，即上文描述的代码架构。
2. **过程层**：`AGENTS.md` 与 `docs/ai/`，记录 AI 如何一步步构造和演进运行时层。

| 项目资产 | 关联的 AI 文档 | 关联方式 |
| --- | --- | --- |
| 根 `README.md` | `AGENTS.md`、`docs/ai/README.md` | README 导航指向 AI 文档，AI 文档约束所有后续 AI 操作 |
| 本架构文档 | `docs/ai/TASKS.md`、`docs/ai/tasks/` | 每条任务记录架构决策（选型、分层、取舍）与实施步骤 |
| 代码与 Git 提交 | `docs/ai/COMMANDS.md`、任务记录"关联提交"字段 | 命令台账记录操作动作，任务记录记录结果，可与提交互相印证 |
| 未来功能迭代 | 新增 `docs/ai/tasks/TASK-XXX-*.md` | 任何新增/修复/重构都必须先登记任务，再改代码，再记录结果 |

AI 文档体系不参与构建与运行，不影响前后端性能；它的价值在于让项目的每一次 AI 介入都可审计、可复现、可交接。具体规则见 [`../AGENTS.md`](../AGENTS.md) 与 [`ai/README.md`](ai/README.md)。
