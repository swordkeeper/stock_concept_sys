# 架构说明

## 1. 总体结构

```text
┌─────────────────────────── frontend/ (Vite + React + TS) ───────────────────────────┐
│ pages/Dashboard → hooks/useQuotes → api/stocks → api/client (fetch /api/v1/...)      │
│ components/StockCard、types/stock、styles/index.css                                   │
└──────────────────────────────────────┬───────────────────────────────────────────────┘
                                       │ Vite dev proxy: /api → http://localhost:8000
┌──────────────────────────────────────▼───────────────────────────────────────────────┐
│ backend/ (FastAPI)                                                                    │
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
| `app/schemas/` | Pydantic 请求/响应模型（`StockQuote`） |
| `app/services/` | 业务编排，屏蔽数据源细节 |
| `app/data_sources/` | 行情数据源接口 `MarketDataSource` 与示例实现 `MockMarketDataSource` |

**扩展方式**：接入真实行情时新增 `data_sources/xxx_source.py` 实现 `MarketDataSource`，在 `services/stock_service.py` 的工厂函数中替换即可，路由与前端无需改动。

### 现有接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/health` | 健康检查 |
| GET | `/api/v1/stocks/quotes` | 行情列表（当前为示例数据） |
| GET | `/api/v1/stocks/{symbol}/quote` | 单只股票行情，未知代码返回 404 |

## 3. 数据存储（文件型数据库）

系统数据库由 `backend/data/` 下的三个明文 CSV 文件组成，由 `app/storage/file_store.py` 中的 `FileStore` 统一读写（UTF-8 带 BOM，方便 Excel 直接打开；临时文件 + 替换的原子写入）：

| 文件 | 类别 | 列 |
| --- | --- | --- |
| `data/data_sources.csv` | 数据源信息 | `id,name,category,position,status,source_url,description,last_fetched_at,last_count,last_error` |
| `data/stocks.csv` | 个股信息 | `symbol,name,market,source,updated_at`（预留，暂无数据） |
| `data/sectors.csv` | 板块信息 | `source,source_name,category,code,name,change_percent,total_volume,total_amount,net_inflow,up_count,down_count,avg_price,constituent_count,lead_stock_*,extras,fetched_at` |
| `data/concept_stocks.json` | 概念成分股 | 单个 JSON 文件：按概念保存股票代码、名称及抓取完成状态（由脚本生成） |

保存某数据源的板块数据时，会先删除该数据源旧行再写入新行，并回写 `data_sources.csv` 的状态、获取时间、条数与错误信息。

## 4. 板块数据源获取

统一入口：`app/data_sources/sector/`

| 文件 | 职责 |
| --- | --- |
| `base.py` | `SectorInfo` 统一板块模型（代码、名称、类别、涨跌幅、成交额、净流入、涨跌家数、领涨股、成分股数量等）与 `SectorDataSource` 抽象 |
| `ths.py` | 同花顺板块数据源：来源网页 **https://q.10jqka.com.cn/gn/**，解析首页 `div.category` 按字母/数字分组列出的全部 351 个概念板块 |
| `ths_stocks.py` | 同花顺概念成分股：从概念详情页 `https://q.10jqka.com.cn/gn/detail/code/{code}/` 读取 `clid`（概念指数代码），调用同花顺公开接口 `http://d.10jqka.com.cn/v2/blockrank/{index_code}/8/d{count}.js` 一次获取全部股票代码和名称 |
| `tdx.py` | 通达信板块数据源（预留，`implemented = False`） |
| `kaipanla.py` | 开盘啦/开盘红板块数据源（预留，`implemented = False`） |
| `__init__.py` | `get_sector_sources()` 注册表，返回 `{source_id: source}` |

脚本（`backend/scripts/`）：

- `test_sector_sources.py`：依次测试三个数据源，输出成功/预留/失败与样例；`--save` 会保存成功获取的数据。
- `fetch_ths_sectors.py`：调用同花顺数据源并保存到 `data/sectors.csv`，同步更新 `data/data_sources.csv`。
- `fetch_ths_concept_stocks.py`：读取 `sectors.csv` 中全部同花顺概念，逐个获取概念详情页 `clid` 并调用同花顺公开板块接口 `d.10jqka.com.cn/v2/blockrank/{index_code}/8/d{count}.js`，只取股票代码（字段 `5`）和名称（字段 `55`），保存为单个 JSON 文件 `data/concept_stocks.json`；支持并发 `--workers`、`--retries`、`--concept`、`--retry-incomplete` 等参数，无需登录。

实现要点（**接口地址、字段映射、解析细节与排查过程完整记录在 [backend/README.md](../backend/README.md) 的“同花顺数据源说明”“同花顺概念成分股”两节**）：

- 概念列表：同花顺板块数据来源网页固定为 `https://q.10jqka.com.cn/gn/`；页面 GBK 编码，使用 Python 标准库 `urllib` + `HTMLParser` 解析首页 `div.category` 内 `span.cate_letter` 分组（`A~E`、`F~J`、`K~O`、`P~T`、`U~Z`、`数字`）及 `div.cate_items` 下 `/gn/detail/code/{概念代码}/` 链接，单次请求获取全部 351 个概念板块（58+81+35+79+95+3），不抓取成分股；每个概念输出代码、名称、类别（`concept`）、扩展字段（所属字母分组 `group`、详情页地址 `detail_url`）；通过 `_is_challenge_page()` 识别 chameleon 校验页/登录跳转页并明确报错。详细 HTML 结构、解析与保存步骤见后端说明。
- 概念成分股：
  1. 从每个概念详情页 `https://q.10jqka.com.cn/gn/detail/code/{概念代码}/` 的隐藏字段 `id="clid"` 提取概念指数代码（如 `302035 → 885728`）；
  2. 调用同花顺公开接口 `http://d.10jqka.com.cn/v2/blockrank/{指数代码}/8/d15.js` 获取 `block.subcodeCount` 与概念名，再按 `ceil(总数/15)*15` 请求一次 `d{数量}.js`（如人工智能 `d1095.js`），总数 ≥3000 时合并 `a3000.js` + `d3000.js`；
  3. 只取 JSONP `items` 中的 `"5"`（股票代码）和 `"55"`（股票名称），忽略全部行情字段，按代码去重；
  4. 匿名详情页第 6 页起会被强制跳转登录页，因此不使用详情页逐页翻页；`blockrank` 接口无需登录，配合并发、HTTP/HTTPS 交替重试和 `--retry-incomplete` 续抓完成全量抓取；
  5. 输出 `data/concept_stocks.json`：351 个概念、64753 条概念-股票关系，351 个全部 `complete=true`，无空名称、无非法代码、无重复。

数据结构示例（`sectors.csv` 前两行）：

```csv
source,source_name,category,code,name,change_percent,total_volume,total_amount,net_inflow,up_count,down_count,avg_price,constituent_count,lead_stock_name,lead_stock_symbol,lead_stock_price,lead_stock_change_percent,extras,fetched_at
ths,同花顺,concept,308614,阿尔茨海默概念,,,,,,,,,,,,,"{""group"": ""A~E"", ""detail_url"": ""http://q.10jqka.com.cn/gn/detail/code/308614/""}",2026-12-16T23:04:24+08:00
```

## 5. 前端分层

| 目录 | 职责 |
| --- | --- |
| `src/api/client.ts` | 统一 `fetch` 封装、错误处理、`/api/v1` 前缀 |
| `src/api/stocks.ts` | 行情接口函数 |
| `src/hooks/useQuotes.ts` | 行情加载与 loading / error 状态 |
| `src/components/` | 无状态展示组件（`StockCard`） |
| `src/pages/` | 页面级组合（`Dashboard`） |
| `src/types/` | 与后端响应对齐的 TypeScript 类型 |
| `src/styles/` | 全局与组件样式 |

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
