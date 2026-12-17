# 后端使用说明

后端基于 Python 3.11+ / FastAPI，负责数据源获取与文件型数据库维护。

## 1. 环境准备

在 `backend` 目录下执行：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

启动接口服务：

```powershell
uvicorn app.main:app --reload --port 8000
```

## 2. 数据库文件（明文 CSV）

数据库位于 `backend/data/`（CSV 为 UTF-8 带 BOM，可直接用 Excel / 记事本打开）。**板块数据按数据源分文件保存，文件名带数据源标识**；映射 JSON 文件同样带数据源前缀：

| 文件 | 类别 | 说明 |
| --- | --- | --- |
| `data/data_sources.csv` | 数据源信息 | 登记数据源、状态、来源网址、最近获取时间/条数/错误 |
| `data/stocks.csv` | 个股信息 | 预留，待个股数据源接入后写入 |
| `data/ths/ths_sectors.csv` | 同花顺板块信息 | 同花顺概念板块列表（清洗后 348 条，原始 351 条） |
| `data/tdx/tdx_sectors.csv` | 通达信板块信息 | 通达信概念板块列表（清洗后 265 条，原始 269 条） |
| `data/kaipanla/kaipanla_sectors.csv` | 开盘啦/开盘红板块信息 | 开盘啦概念板块列表（清洗后 685 条，原始 717 条；按数据源分文件） |
| `data/ths/ths_concept_stocks.json` | 同花顺概念成分股 | 同花顺概念 → 股票代码/名称（已按规则清洗），由 `fetch_ths_concept_stocks.py` 生成、`apply_concept_filters.py` 清洗 |
| `data/tdx/tdx_concept_stocks.json` | 通达信概念映射 | 通达信概念 ↔ 全 A 股所属概念（双向，已按规则清洗），由 `fetch_tdx_concept_stocks.py` 生成、`apply_concept_filters.py` 清洗 |
| `data/kaipanla/kaipanla_concept_stocks.json` | 开盘啦概念映射 | 开盘啦概念 ↔ 全 A 股所属概念（双向，已按规则清洗地域概念），由 `fetch_kaipanla_concept_stocks.py` 生成、`apply_concept_filters.py` 清洗 |
| `data/ths/ths_filters.json` | 同花顺筛选规则 | 用户可编辑的概念筛选规则文件，内置 3 条规则（删除 同花顺出海50、同花顺漂亮100、同花顺中特估100） |
| `data/ths/ths_sectors_removed.csv` | 同花顺被删除概念 | 筛选时移出的 3 个概念行（19 列结构同主文件） |
| `data/ths/ths_concept_stocks_removed.json` | 同花顺被删除映射 | 被移出的 3 个概念及其成分股、213 只受影响股票及被删概念 |
| `data/tdx/tdx_filters.json` | 通达信筛选规则 | 用户可编辑的概念筛选规则文件，内置 4 条规则（删除 通达信88、含H股、含B股、含GDR） |
| `data/tdx/tdx_sectors_removed.csv` | 通达信被删除概念 | 筛选时移出的 4 个概念行（19 列结构同主文件） |
| `data/tdx/tdx_concept_stocks_removed.json` | 通达信被删除映射 | 被移出的 4 个概念及其成分股、366 只受影响股票及被删概念 |
| `data/kaipanla/kaipanla_filters.json` | 开盘啦筛选规则 | 用户可编辑的概念筛选规则文件，内置 `region` 规则（删除 32 个地域概念） |
| `data/kaipanla/kaipanla_sectors_removed.csv` | 开盘啦被删除概念 | 清洗时删除的 32 个地域类概念行（19 列结构同主文件） |
| `data/kaipanla/kaipanla_concept_stocks_removed.json` | 开盘啦被删除映射 | 被删除的 32 个地域概念及其成分股、4171 只受影响股票及被删概念 |

命名规则：板块数据按数据源分目录、分文件保存，路径为 `data/{source_id}/{source_id}_sectors.csv`（如 `data/ths/ths_sectors.csv`、`data/tdx/tdx_sectors.csv`、`data/kaipanla/kaipanla_sectors.csv`），由 `FileStore.sector_file(source_id)` 统一生成路径，不再混在同一个 `sectors.csv` 中。

## 3. 板块数据源

板块数据源代码位于 `app/data_sources/sector/`：

| 模块 | 数据源 | 状态 | 来源网页 |
| --- | --- | --- | --- |
| `ths.py` | 同花顺 | 已实现 | **https://q.10jqka.com.cn/gn/** |
| `tdx.py` | 通达信 | 已实现 | 通达信行情服务器 TCP 协议（默认端口 7709），板块文件 `block_gn.dat` |
| `tdx_stocks.py` | 通达信（概念成分股与全 A 股映射） | 已实现 | 同上：`block_gn.dat` + 三市场证券列表接口 |
| `kaipanla.py` | 开盘啦/开盘红 | 已实现 | 开盘啦 App 公开 HTTP 接口（全市场清单 `GetInterviewsByDateStock` + 个股概念 `GetConceptJXBKw23`） |

### 同花顺数据源说明（概念板块列表）

- **数据来源网页：https://q.10jqka.com.cn/gn/**（同花顺概念板块首页）。
- 获取内容：只抓取该网页首页分类区（`div.category`）按字母/数字分组列出的**全部概念板块名称**，即 `A~E`、`F~J`、`K~O`、`P~T`、`U~Z`、`数字` 六组链接，每个板块包含概念代码、概念名称、所属分组和详情页地址。此步骤不抓取具体板块的成分股，也不抓取个股所属板块。
- 请求方式：单次 `GET https://q.10jqka.com.cn/gn/`，请求头带桌面浏览器 `User-Agent`、`Referer: https://q.10jqka.com.cn/gn/`、`Accept-Language: zh-CN,zh;q=0.9`；页面编码为 **GBK**，按 GBK 解码（异常时 `errors="replace"`）。首页分组列表由服务端直接输出，不需要翻页、不需要登录、不需要分析接口。
- HTML 结构（关键片段）：
  - 外层：`<div class="category ...">`；
  - 每个分组：`<div class="cate_group">`，内有一个 `<span class="cate_letter">A~E</span>` 和 `<div class="cate_items">`；
  - 每个概念：`<a href="http://q.10jqka.com.cn/gn/detail/code/308614/">阿尔茨海默概念</a>`，链接特征为 `/gn/detail/code/{概念代码}/`。
- 解析实现（`app/data_sources/sector/ths.py`）：
  - `_CategoryParser(HTMLParser)` 用 `div` 深度判断进入/离开 `div.category` 区域；
  - 遇到 `span.cate_letter` 时记录当前字母分组文本（去空白），并在 `self.groups` 追加分组；
  - 遇到 `a` 标签时记录 `href`，用正则 `/gn/detail/code/(\d+)/` 提取概念代码、标签文本作为概念名称（`html.unescape` + 去空白）；
  - 按页面顺序遍历全部分组与概念，按概念代码去重，生成 `SectorInfo(source="ths", code=…, name=…, category="concept", extra={"group": 分组字母, "detail_url": 详情页地址})`；
  - 解析结果为空时抛异常；用 `_is_challenge_page()` 识别同花顺 chameleon 反爬校验页/登录跳转页（页面既不包含 `cate_group` 也不包含 `<table` 时判定异常）；
  - 仅使用 Python 标准库（`urllib`、`HTMLParser`、`re`），无第三方依赖。
- 抓取原始结果（2026-12-16 抓取，清洗前）：共 **351 个概念板块**，分组数量：`A~E` 58、`F~J` 81、`K~O` 35、`P~T` 79、`U~Z` 95、`数字` 3；概念代码 351 个唯一、概念名称 351 个唯一、无空名称；与网页首页分组列表及人工截图逐项核对一致（逐项统计为 58+81+35+79+95+3=351）。
- 经 `ths_filters.json` 规则清洗后（2026-12-17）：删除 3 个概念（同花顺出海50、同花顺漂亮100、同花顺中特估100）、250 条关系、影响 213 只股票；主文件保留 **348 个概念、64503 条关系**，被删内容另存 `data/ths/ths_sectors_removed.csv` 与 `data/ths/ths_concept_stocks_removed.json`；`data_sources.csv` 中 `ths.last_count=348`。
- 保存结果：
  - `scripts/fetch_ths_sectors.py` 调用 `ThsSectorDataSource.fetch_sectors()`；
  - `FileStore.save_sector_items()` 覆盖写入该数据源专属文件 `data/ths/ths_sectors.csv`（351 条新行；`extras` 列保存 `{"group": 分组, "detail_url": 详情页地址}`，并写 `fetched_at`），同时更新 `data/data_sources.csv` 中 `ths` 的 `status=enabled`、`last_count=351`、`last_fetched_at`、清空 `last_error`。
- 复现命令：`python scripts/fetch_ths_sectors.py`（只测试不保存加 `--no-save`）。

## 4. 使用方式

在 `backend` 目录下、激活虚拟环境后运行：

```powershell
# 测试三个板块数据源（同花顺 / 通达信 / 开盘啦均已实现）
python scripts/test_sector_sources.py

# 只测试同花顺
python scripts/test_sector_sources.py --source ths

# 获取同花顺概念板块列表并保存到 data/ths/ths_sectors.csv、更新 data/data_sources.csv
python scripts/fetch_ths_sectors.py

# 只获取不保存
python scripts/fetch_ths_sectors.py --no-save

# 抓取所有概念下的全部股票（仅代码和名称），保存为一个 JSON 文件
python scripts/fetch_ths_concept_stocks.py

# 只抓取单个概念（概念名或代码），不写文件
python scripts/fetch_ths_concept_stocks.py --concept 人工智能 --no-save

# 获取通达信全部概念板块并保存到 data/tdx/tdx_sectors.csv、更新 data/data_sources.csv
python scripts/fetch_tdx_sectors.py

# 只获取通达信概念板块不保存
python scripts/fetch_tdx_sectors.py --no-save

# 抓取通达信全部概念 + 全 A 股所属概念映射，保存到 data/tdx/tdx_concept_stocks.json
python scripts/fetch_tdx_concept_stocks.py

# 只抓取不写文件
python scripts/fetch_tdx_concept_stocks.py --no-save

# 获取开盘啦全部概念板块并保存到 data/kaipanla/kaipanla_sectors.csv、更新 data/data_sources.csv
python scripts/fetch_kaipanla_sectors.py

# 只获取开盘啦概念板块不保存
python scripts/fetch_kaipanla_sectors.py --no-save

# 抓取开盘啦全部概念 + 全 A 股所属概念映射，保存到 data/kaipanla/kaipanla_concept_stocks.json
python scripts/fetch_kaipanla_concept_stocks.py

# 指定并发数/超时/只抓取不写文件
python scripts/fetch_kaipanla_concept_stocks.py --workers 16 --timeout 10 --no-save

# 按规则文件执行概念筛选/清洗（三个数据源通用，被删内容另存为 *_removed 文件）
python scripts/apply_concept_filters.py

# 只处理指定数据源，或只检查命中不写文件
python scripts/apply_concept_filters.py --source kaipanla
python scripts/apply_concept_filters.py --source kaipanla --dry-run
```

### 同花顺概念成分股（股票代码 + 名称）

目标：对 `ths_sectors.csv` 里的 351 个同花顺概念，逐个获取该概念下**全部股票**，只保留股票代码和名称，保存为单个 JSON 文件 `ths_concept_stocks.json`。**全部使用同花顺公开数据，不需要登录、Cookie、验证码或第三方库。**

#### 为什么不按详情页一页页翻

概念详情页（`https://q.10jqka.com.cn/gn/detail/code/{概念代码}/`）的股票表格每页 10 只，页面内部翻页地址是 `https://q.10jqka.com.cn/gn/detail/code/{概念代码}/page/{页码}/`（第 1 页为概念详情首页）。实测发现：
- 匿名访问第 1~5 页（50 只）正常，表格 `table.m-table.m-pager-table` 可解析；
- 第 6 页起（无论是直接访问 URL、点击“下一页”，还是请求 AJAX 分页接口）都会被同花顺强制跳转到 `https://upass.10jqka.com.cn/login?...` 登录页；
- 大多数概念股票数超过 50 只（例如人工智能 1088 只、共 109 页），因此逐页翻页方式无法匿名抓全，已弃用。

#### 实际采用的方法（两步）

**第 1 步：概念代码 → 同花顺概念指数代码（`clid`）**

- 请求概念详情页：`GET https://q.10jqka.com.cn/gn/detail/code/{概念代码}/`（即首页概念链接指向的地址；GBK 解码；请求头带桌面浏览器 UA 和 `Referer: https://q.10jqka.com.cn/gn/`）。
- 在页面 HTML 中解析隐藏字段，例如：
  ```html
  <input type="hidden" id="clid" value='885728'>
  ```
- 实现：`fetch_concept_index_code()` 用正则匹配 `id="clid"` 对应的 `value`（兼容属性顺序颠倒的情况），取到的就是该概念对应的同花顺概念指数代码（8 开头）。
- 实测例子：`人工智能` 概念代码 `302035` → `clid=885728`；`BC电池` `309084` → `886053`；`自由贸易港` `306398` → `885764`；`阿尔茨海默概念` `308614` → `886056`。
- 失败重试 5 次，间隔递增（0.4s、0.8s…）。

**第 2 步：调用同花顺公开板块排行接口，一次拿全成分股**

- 接口地址（JSONP）：
  - `http://d.10jqka.com.cn/v2/blockrank/{指数代码}/8/{后缀}.js`
  - 备用协议：`https://d.10jqka.com.cn/v2/blockrank/{指数代码}/8/{后缀}.js`
- 请求头带桌面浏览器 UA、`Referer: https://q.10jqka.com.cn/`。
- 请求流程（`fetch_concept_stocks()`）：
  1. 先请求 `后缀 = d15`（即 `d15.js`），解析得到 `block.name`（概念名称）、`block.subcodeCount`（接口统计的成分股数量）和前 15 条 `items`；
  2. 若 `subcodeCount > 15`：
     - 当 `subcodeCount < 3000`：计算 `size = max(15, ceil(subcodeCount / 15) * 15)`，再请求一次 `d{size}.js`（例如人工智能 `subcodeCount=1088` → 请求 `d1095.js`，返回 1088 条）；若第一次 `d15.js` 的条数已足够则无需第二次请求；
     - 当 `subcodeCount >= 3000`：依次请求 `a3000.js` 与 `d3000.js` 并合并（当前 351 个概念中最大为融资融券 3895 只，走此分支）；
  3. 每个概念通常只需 **2 次请求**（`d15.js` + 一次全量 `d{size}.js`），少数大概念 3 次，即可拿到全部成分股，无需翻页。
- 返回格式与字段映射：
  - 返回内容是 JSONP，形如 `quotebridge_v2_blockrank_885728_8_d1095({...})`；`_parse_jsonp()` 截取第一个 `{` 到最后一个 `}` 之间的文本，`json.loads` 解析（按 UTF-8 解码，失败回退 GBK）。
  - `block.subcodeCount`：接口声明的成分股数量；`block.name`：概念名称。
  - `items`：成分股数组；每个元素只取两个字段：
    - `"5"` → 股票代码（6 位数字，如 `688256`）；
    - `"55"` → 股票名称（如 `寒武纪`）。
  - 其他字段（`"10"` 现价、`"199112"` 涨跌幅、`"19"` 成交额、`"1968584"` 换手率等）全部忽略。
- 清洗与判定：
  - 过滤股票代码不是 6 位数字或名称为空的条目，按股票代码去重并保持接口返回顺序；
  - `total_count` 保存接口 `subcodeCount`，`stock_count` 保存实际解析条数；`complete = len(stocks) > 0`（接口返回的 `items` 已全部解析即视为完成）；
  - 解析异常、请求失败或未拿到任何股票时记录 `error`，不会写入错误的“完整”状态。
- 重试与容错：
  - `d.10jqka.com.cn` 偶发 502/504；`_fetch_blockrank()` 默认重试 6 次，在 HTTP/HTTPS 之间交替，并做 `0.5s × (attempt+1)` 的退避等待；
  - 全量脚本 `fetch_ths_concept_stocks.py` 使用 `ThreadPoolExecutor` 并发（默认 `--workers 4`，首次全量运行时用了 6），每 10 个概念及结束时原子写入 JSON（临时文件 + `os.replace`）；
  - 个别概念仍失败时可用 `--retry-incomplete` 读取已有 JSON，只重抓 `complete=false` 的概念并合并（实际用 `--workers 2` 补抓两轮后全部完成）。

#### 输出 JSON 结构（`backend/data/ths/ths_concept_stocks.json`）

- 顶层字段：
  - `source` = `"ths"`，`source_name` = `"同花顺"`，`source_url` = `"https://q.10jqka.com.cn/gn/"`，`updated_at`（ISO 时间）；
  - `concept_count`（概念总数）、`finished_concept_count`（已抓取数）、`complete_concept_count`、`incomplete_concept_count`、`total_stock_links`（概念-股票关系总条数）；
  - `concepts`：概念数组。
- 每个概念字段：
  - `code`（同花顺概念代码，如 `302035`）、`name`（概念名称）、`index_code`（`clid` 概念指数代码，如 `885728`）；
  - `total_count`（接口 `subcodeCount`）、`stock_count`（实际解析数）、`complete`（是否完成）、`error`（失败原因，成功为空字符串）；
  - `stocks`：`[{"code": "股票代码", "name": "股票名称"}, ...]`。
- 当前结果（2026-12-16 抓取并校验）：
  - 351 个概念全部有数据，`complete_concept_count=351`、`incomplete_concept_count=0`；
  - 概念代码与 `ths_sectors.csv` 中 351 个同花顺概念完全一致（无缺无多）；
  - 共 **64753 条**概念-股票关系；股票数为 4（赛马概念）~ 3895（融资融券）；
  - 空股票名 0、非法代码 0、概念内重复代码 0、概念重名 0；
  - 示例：人工智能（`302035`，`index_code=885728`）1088 只，首条 `688256 寒武纪`，包含 `301391 卡莱特`；BC电池（`309084`，`index_code=886053`）52 只。
  - **接口计数差异说明**：5 个概念的 `subcodeCount` 比 `items` 明细多 1：抽水蓄能（82/81）、三胎概念（212/211）、融资融券（3896/3895）、新能源汽车（1070/1069）、一带一路（803/802）；检查明细无空值、无重复，属同花顺接口自身计数与明细条数不一致；程序保留 `total_count` 与 `stock_count` 两个值供核对。

#### 使用方式

```powershell
# 全量抓取 351 个概念的全部股票并保存 JSON
python scripts/fetch_ths_concept_stocks.py

# 只抓单个概念（不写文件）
python scripts/fetch_ths_concept_stocks.py --concept 人工智能 --no-save

# 指定并发数和重试次数
python scripts/fetch_ths_concept_stocks.py --workers 6 --retries 5

# 只重试已有输出文件中未完成的概念
python scripts/fetch_ths_concept_stocks.py --retry-incomplete --workers 2
```

参数：`--concept`（概念名或概念代码）、`--limit-concepts`、`--workers`、`--retries`、`--timeout`、`--output`、`--no-save`、`--retry-incomplete`。

### 通达信数据源说明（概念板块列表与全 A 股映射）

通达信数据全部来自**通达信行情服务器 TCP 协议**（默认端口 7709）。免费、无需登录、无需安装通达信客户端、**不使用通达信桌面程序 TQ**、也不通过网页爬取；仅使用 Python 标准库 `socket`/`struct`/`zlib` 实现。

#### 数据来源是什么

- 通达信行情服务器对外提供若干板块数据文件，`block_gn.dat` 是其中的**概念板块文件**（`gn` = 概念）：服务器上还有 `block_fg.dat`（风格板块）、`block_zs.dat`（指数板块）、`block.dat` 等。
- `block_gn.dat` **不是本机文件，也不是网址**，而是行情服务器上的文件名；程序连接服务器后通过协议请求该文件内容，直接下载到内存解析，不落盘。`data/data_sources.csv` 中 `tdx` 行的 `source_url=tdx://block_gn.dat` 只是数据来源标识（协议 + 服务器文件名）。
- 概念与股票的对应关系就保存在这个文件里：**每个板块名称就是一个概念，板块记录里直接带有该概念下全部股票的 6 位代码**。
- 没有采用本机通达信安装目录 `E:\dbtdx`（其下没有 `block_gn.dat`，且本地数据为 2026-03 的旧数据）；也没有使用 TQ（免费行情服务器协议已能拿到完整数据，不需要启动桌面程序或登录）。

#### 连接与协议

- 默认服务器列表（2026-12-17 实测可连通，见 `app/data_sources/sector/tdx.py` 的 `DEFAULT_HOSTS`）：
  - `115.238.56.198:7709`、`115.238.90.165:7709`、`60.12.136.250:7709`、`180.153.18.170:7709`、`60.191.117.167:7709`；
  - 某个服务器连接或请求失败时自动切换下一个服务器重试（退避 `0.3s × 尝试次数`）。
- 连接流程：TCP 建立连接 → 依次发送 3 个 setup 握手包（`0c 02 18 93 00 01 03 00 03 00 0d 00 01`、`0c 02 18 94 00 01 03 00 03 00 0d 00 02`、`0c 03 18 99 00 01 20 00 20 00 db 0f ...`）→ 发送业务请求。
- 请求帧格式：`0c` + 序号(4 字节) + `01` + 长度(2 字节)×2 + 类型(2 字节) + 请求体，其中长度字段 = 请求体长度 + 2。
- 响应帧格式：16 字节头（前 12 字节保留，后 4 字节为压缩长度 `zip_size` 与原始长度 `raw_size`），随后读取 `zip_size` 字节响应体；若 `zip_size != raw_size`，用 `zlib.decompress` 解压。

#### 第 1 步：获取全部概念及概念下的股票代码（`block_gn.dat`）

**下载流程**（`TdxHqClient.get_block_file()`）：

1. 取文件元信息：请求类型 `0x02c5`，请求体为 40 字节文件名（`block_gn.dat` 后补 `\x00`），响应解析 `<I` 得到文件大小（实测 `size=757083`，约 757 KB）；
2. 分块下载：请求类型 `0x06b9`，请求体为 `<II` 起始偏移、本次长度 + 100 字节文件名；每块长度 `min(30000, size - start)`，按偏移顺序拼接直到达到文件大小（26 块，约 1 秒）。

**文件结构与解析**（`parse_block_file()`）：

- 前 384 字节为文件头（开头可见 `Registry ver:1.0 (1999-9-28)` 字样）；
- 第 384~386 字节：2 字节板块数量，当前为 **269**；
- 之后每个板块固定占一条记录：
  - 板块名称：9 字节（GBK，`\x00` 结尾），如 `一带一路`、`人工智能`；
  - 成分股数量：2 字节（`<H`）；
  - 板块类型：2 字节（`<H`，当前全部为 `2`）；
  - 成分股代码区：固定 2800 字节，每只股票占 7 字节（6 位代码 + `\x00`，GBK），因此**每个板块最多 400 只**（`2800 / 7 = 400`），不足部分用 `\x00` 填充；
  - 读完 `成分股数量 × 7` 字节后跳过该记录剩余字节，直接进入下一个板块。
- 概念如何得到：**遍历每个板块，取其板块名称即一个概念**；成分股数量写入 `constituent_count`；成分股代码就是该概念下的股票代码列表。
- **通达信概念板块没有数字代码，因此以板块名称作为板块标识（`code`）**。
- 数据源类 `TdxSectorDataSource` 把每个板块转为 `SectorInfo(source="tdx", code=板块名, name=板块名, category="concept", constituent_count=成分股数, extra={"block_type": 类型, "block_file": "block_gn.dat"})`。
- 抓取原始结果（2026-12-17 抓取，清洗前）：共 **269 个概念板块**（板块名称无重复、无空值），概念-股票关系 **41447 条**，每板块成分股 11 ~ 400 只（单板块上限 400 只是通达信 `block_gn.dat` 格式的固定容量）。
- 经 `tdx_filters.json` 规则清洗后（2026-12-17）：删除 4 个概念（通达信88、含H股、含B股、含GDR）、393 条关系、影响 366 只股票；主文件保留 **265 个概念、41054 条关系**，被删内容另存 `data/tdx/tdx_sectors_removed.csv` 与 `data/tdx/tdx_concept_stocks_removed.json`；`data_sources.csv` 中 `tdx.last_count=265`。
- 保存结果：`scripts/fetch_tdx_sectors.py` 调用 `TdxSectorDataSource.fetch_sectors()`，`FileStore.save_sector_items()` 覆盖写入该数据源专属文件 `data/tdx/tdx_sectors.csv`（原始抓取 269 条），同时更新 `data/data_sources.csv` 中 `tdx` 的 `status=enabled`、`last_count=269`、`last_fetched_at`、清空 `last_error`；清洗后 `last_count` 更新为 265。
- 复现命令：`python scripts/fetch_tdx_sectors.py`（只测试不保存加 `--no-save`）。

#### 第 2 步：获取全 A 股名称并与概念代码关联（`tdx_concept_stocks.json`）

`block_gn.dat` 里的成分股只有 6 位代码，没有名称和市场，所以还需要从同一套通达信行情服务器获取全市场证券列表，再用代码把名称、市场关联上去。

- 证券数量接口：类型 `0x044e`，请求体 `<H market` + 固定 4 字节，响应 `<H` 为数量；实测深圳 24992、上海 28109、北京 398。
- 证券列表接口（新版 `stock_list` 协议）：
  - 类型 `0x044d`，请求体 `<H market, I start, I count, I 0>`，每页 `count=1000`，按证券数量翻页；
  - `market=0` 深圳、`market=1` 上海、`market=2` 北京；
  - 响应前 2 字节为条数，之后每条 37 字节：代码 6 字节、成交量单位 2 字节、名称 8 字节（GBK）、保留 8 字节、未知 4 字节、小数位 1 字节、昨收 4 字节、未知 2 字节×2；解析时名称做 GBK 容错解码并去除 `\x00`。
  - 不使用旧版 `stock_list_b`（类型 `0x0450`）：旧接口不支持北交所（`market=2` 超时），且个别证券名称按 GBK 严格解码会报错，因此统一用新版 `0x044d`。
- A 股筛选规则（`app/data_sources/sector/tdx_stocks.py` 的 `A_SHARE_PREFIXES`，排除指数、基金、债券、B 股等）：
  - 深圳：`000`、`001`、`002`、`003`、`300`、`301`、`302`（`302132 中航成飞` 为 302 开头的新代码段）；
  - 上海：`600`、`601`、`603`、`605`、`688`、`689`；
  - 北京：`920`（北交所 398 条证券中 `920xxx` 361 只为股票，其余 821/810/899/910 为债券、指数等）。
- 关联方式（`fetch_tdx_concept_stock_mapping()`）：
  1. 先把三个市场证券列表筛成 `代码 → {code, name, market}` 字典（全 A 股 **5587 只**：上证 2319、深证 2907、北证 361）；
  2. 遍历 `block_gn.dat` 的每个概念，逐个取成分股代码到字典中匹配，命中则补上名称和市场，写入该概念的 `stocks`；同时在反向表 `股票代码 → [概念名...]` 中追加该概念名；
  3. 匹配不到的代码记入 `unmatched_codes`（本次为 0 个）；
  4. 最后输出两份视图：`concepts`（概念 → 成分股）与 `stocks`（全部 A 股 → 所属概念，无概念的股票 `concepts` 为空数组）。
- 当前结果（2026-12-17 抓取）：
  - 全部 A 股 **5587 只**，其中有概念归属的 **5398 只**，无任何概念的 189 只；
  - 概念-股票关系 **41447 条**，`block_gn.dat` 中全部代码均能在 A 股名单中匹配（未匹配代码 0 个）；
  - 单个股票最多属于 47 个概念（`000988 华工科技`、`002236 大华股份`），最少 0 个；
  - 示例：`300750 宁德时代`（sz）属于 `通达信88、海峡西岸、含H股、锂电池、固态电池、钠电池、特斯拉、电池回收、小米汽车、低空经济` 10 个概念；`920445 龙竹科技`（bj）属于 `海峡西岸、跨境电商`。
- 输出文件 `backend/data/tdx/tdx_concept_stocks.json` 结构：
  - 顶层：`source="tdx"`、`source_name="通达信"`、`source_url="tdx://block_gn.dat"`、`updated_at`、`concept_count`、`stock_count`、`stock_with_concept_count`、`total_stock_links`、`market_stock_counts={"sz","sh","bj"}`、`unmatched_code_count`、`unmatched_codes`；
  - `concepts`：`[{"code": 板块名, "name": 板块名, "block_type": 2, "stock_count": N, "stocks": [{"code","name","market"}]}]`（概念 → 成分股）；
  - `stocks`：`[{"code","name","market","concept_count","concepts": [概念名...]}]`（全部 A 股 → 所属概念，无概念时 `concepts` 为空数组）。
- 复现命令：`python scripts/fetch_tdx_concept_stocks.py`（参数：`--timeout`、`--retries`、`--output`、`--no-save`）。

#### 试错与修正（保留探索过程）

- 本地通达信目录 `E:\dbtdx` 无 `block_gn.dat`，放弃本地文件方案；
- 初用 pytdx `get_and_parse_block_info` 时把总文件大小当作每块长度传入，抓到 1.48MB 重复数据、解析错乱；改为每块传 `min(30000, size-start)` 后正确得到 757083 字节、269 个板块；
- 旧版证券列表接口：上海第 1 页因个别名称 GBK 解码异常抛错，北京市场所有可达服务器超时；查阅 pytdx 文档、mootdx issue 与 tdxlite 协议文档后改用新版 `0x044d` 协议并容错解码；
- 曾尝试用本地 `tdxzs.cfg` 给概念名配 880xxx 数字代码，仅 233/269 能匹配，放弃，确定以板块名作为 `code`；
- 初次 A 股过滤只写了 `000/001/002/003/300/301`，导致 `302132 中航成飞` 被漏掉（概念代码未匹配 1 个），补充 `302` 前缀后未匹配为 0；
- 结论：全程未使用 TQ，免费免登录的行情服务器协议即可完成。

#### 使用方式

```powershell
# 获取通达信全部概念板块并保存到 data/tdx/tdx_sectors.csv、更新 data/data_sources.csv
python scripts/fetch_tdx_sectors.py

# 只获取不保存
python scripts/fetch_tdx_sectors.py --no-save

# 抓取全部概念 + 全 A 股所属概念映射，保存到 data/tdx/tdx_concept_stocks.json
python scripts/fetch_tdx_concept_stocks.py

# 指定超时与重试次数，或只抓取不写文件
python scripts/fetch_tdx_concept_stocks.py --timeout 8 --retries 4 --no-save
```

### 开盘啦/开盘红数据源说明（概念板块列表与全 A 股映射）

#### 数据来源是什么

- 数据来自**开盘啦 App（包名 `com.aiyu.kaipanla`）的公开 HTTP 接口**，免费、无需登录、无需 Token、无需抓包/模拟器/桌面客户端，仅使用 Python 标准库 `urllib`。
- 开盘红与开盘啦为同一公司发布的两款 App；本次验证的是开盘啦 App 的公开接口，开盘红是否完全共用同一接口未单独抓包验证。
- PC 端官网 `https://www.kaipanla.com/` 目前只是 App 下载落地页，其 JS 中没有任何板块/概念数据接口，因此未采用网页方案。
- 开盘啦的个股概念以**开盘啦自有板块代码**标识（`801xxx` / `803xxx`），例如 `801159 机器人概念`、`801001 芯片`、`801807 算力`、`801845 玻璃基板`、`803023 AI应用`；接口同时返回概念名称，不需要像通达信那样用板块名充当代码。
- 请求要求：`User-Agent` 必须为 Dalvik 风格（如 `Dalvik/2.1.0 (Linux; U; Android 12; ALN-AL00 Build/W528JS)`），参数需带 `apiv=w47`、`VerSion=6.2.20.2`；个股 F10 接口不需要 `Token`/`UserID`（可不传或传 `0`）。

#### 接口与获取流程

1. **全市场 A 股清单**（`GetInterviewsByDateStock`）：
   - `POST https://apphwshhq.longhuvip.com/w1/api/index.php`
   - 参数：`Order=1`、`a=GetInterviewsByDateStock`、`st=1000`、`c=StockLineData`、`PhoneOSNew=1`、`DeviceID=...`、`VerSion=5.23.0.4`、`DEnd=YYYY-MM-DD`、`Index=分页偏移`、`DStart=YYYY-MM-DD`、`apiv=w44`、`Type=2`、`Token=0`、`UserID=0`；
   - 响应：`{"List": [[代码, 名称, ...共16列], ...], "Count": 5577, "errcode": "0"}`；每页最多 1000 条，按 `Count` 翻页（6 页）；
   - `DStart=DEnd=当天`，若当天无数据则向前回退最多 10 个自然日；
   - 行第 0 列为 6 位代码、第 1 列为股票名称；第 10 列是“北交所、西部大开发”这类简要板块字符串，**只是展示用、并不完整，不用于生成映射**；
   - 按 A 股前缀筛选：深证 `000/001/002/003/300/301/302`、上证 `600/601/603/605/688/689`、北证 `920`。本次得到 **5577 只**（上证 2314、深证 2904、北证 359）。
2. **个股所属概念**（`GetConceptJXBKw23`，个股 F10 概念题材）：
   - `POST https://apparticle.longhuvip.com/w1/api/index.php`
   - 参数：`a=GetConceptJXBKw23`、`c=StockF10Basic`、`PhoneOSNew=1`、`DeviceID=...`、`VerSion=6.2.20.2`、`Red=0`、`apiv=w47`、`StockID=股票代码`；
   - 响应：`{"List": [{"CCode": "801845", "CName": "玻璃基板", "Analysis": "..."}, ...], "errcode": 0}`；
   - `List` 即该股票在开盘啦 App 中挂的全部概念/板块标签（0 ~ 72 个），`CCode` 为概念代码、`CName` 为概念名称、`Analysis` 为入选理由（本项目只保留代码和名称）。
3. **实现位置**（`app/data_sources/sector/kaipanla.py`）：
   - `_post_json()`：urlencoded POST + JSON 解析，失败按 `0.3s × 尝试次数` 退避重试；
   - `fetch_kaipanla_stock_universe()`：分页拉取全市场 A 股清单（代码、名称、市场）；
   - `fetch_stock_concepts()`：查询单只股票的全部概念标签；
   - `fetch_kaipanla_concept_stock_mapping()`：默认 16 线程并发查询全部 A 股（`--workers` 可调），再反向聚合；
   - `KaipanlaSectorDataSource.fetch_sectors()`：复用上述映射结果生成概念板块列表（`SectorInfo`）。

#### 概念与股票如何关联

1. 先拿到全 A 股清单（代码、名称、市场）；
2. 对每只股票调用 `GetConceptJXBKw23`，得到 `CCode → CName` 标签列表；
3. 按概念代码聚合：
   - **概念集合**：所有出现过的 `CCode → CName`（原始抓取 **717 个**，代码与名称均无重复、无空值；清洗地域概念后为 **685 个**，见下文“数据清洗”）；
   - **概念 → 成分股**：把该股票追加到其每个标签对应概念的 `stocks`，并统计 `stock_count`；
   - **股票 → 所属概念**：保留该股标签顺序写入 `concepts`，`concept_count` 为标签数量；没有标签时为空数组；
4. 当前结果（2026-12-17 抓取，股票清单交易日 2026-12-17；**清洗前**原始数据）：
   - 概念 **717 个**，概念-股票关系 **90527 条**；
   - 全 A 股 **5577 只**，其中有概念归属 **5576 只**、无任何概念 **1 只**（`300899 上海凯鑫`）；
   - 单概念成分股 3 ~ 2294 只（最大为 `801572 中报增长` 2294 只、`801573 三季报增长` 2246 只、`801085 人工智能` 1532 只、`801159 机器人概念` 1316 只）；
   - 单只股票最多属于 **72 个概念**（`002236 大华股份`），平均约 16.2 个；
   - 示例：`300750 宁德时代`（sz）属于 28 个概念（固态电池、锂电池、动力电池、储能、新能源汽车、特斯拉概念、钠电池、福建……）；`920445 龙竹科技`（bj）属于 一带一路、北交所、外贸、平台经济、海峡两岸、电子商务、福建 等概念；
   - 说明：开盘啦个股概念标签本身包含概念、地域、风格、财报等类型（如 `广东省`、`三季报增长`、`高股息精选`、`超跌`），与 App 内“所属概念/板块”展示一致，本数据源不做二次过滤。

#### 输出文件与结构

- **概念板块列表** `backend/data/kaipanla/kaipanla_sectors.csv`（原始抓取 717 条，清洗后 685 条，19 列与其他数据源一致）：
  - `source="kaipanla"`、`source_name="开盘啦/开盘红"`、`category="concept"`、`code=概念代码`、`name=概念名称`、`constituent_count=成分股数`；
  - `extras` 保存 `{"api": "StockF10Basic.GetConceptJXBKw23", "trade_date": "2026-12-17"}`；
  - 同时更新 `data/data_sources.csv` 中 `kaipanla` 行的 `status=enabled`、`last_count=717`（清洗后为 685）、`last_fetched_at`、清空 `last_error`。
- **概念与股票映射** `backend/data/kaipanla/kaipanla_concept_stocks.json`：
  - 顶层：`source="kaipanla"`、`source_name="开盘啦/开盘红"`、`source_url`、`updated_at`、`trade_date`、`concept_count`、`stock_count`、`stock_with_concept_count`、`stock_without_concept_count`、`total_stock_links`、`market_stock_counts={"sz","sh","bj"}`；
  - `concepts`：`[{"code": 概念代码, "name": 概念名称, "stock_count": N, "stocks": [{"code","name","market"}]}]`（概念 → 成分股）；
  - `stocks`：`[{"code","name","market","concept_count","concepts": [概念名...]}]`（全部 A 股 → 所属概念，无概念时为空数组）。

#### 概念筛选规则与数据清洗（三数据源通用机制）

> 完整规则说明（字段定义、匹配语义、执行流程、被删文件结构、添加筛选条件示例、后续扩展位置）见 [docs/CONCEPT_FILTER.md](../docs/CONCEPT_FILTER.md)。

- 三个数据源各有一份**用户可编辑的筛选规则文件**，放在 `backend/data/{source}/` 子目录中，文件名以数据源开头：
  - `ths_filters.json`（同花顺）：内置 3 条规则：`remove-ths-overseas50`（同花顺出海50）、`remove-ths-beautiful100`（同花顺漂亮100）、`remove-ths-zhongtegu100`（同花顺中特估100）；
  - `tdx_filters.json`（通达信）：内置 4 条规则：`remove-tdx88`（通达信88）、`remove-h-share`（含H股）、`remove-b-share`（含B股）、`remove-gdr`（含GDR）；
  - `kaipanla_filters.json`（开盘啦/开盘红）：内置 `region` 规则（删除地域类概念）。
- 规则文件结构示例：

```json
{
  "source": "kaipanla",
  "source_name": "开盘啦/开盘红",
  "rules": [
    {
      "id": "region",
      "enabled": true,
      "description": "删除地域类概念（省份/城市/区域/自贸区等）",
      "match": {
        "codes": ["801457", "..."],
        "names": ["武汉", "..."],
        "name_contains": ["自贸区"],
        "name_regex": ["^.*概念$"]
      }
    }
  ]
}
```

- 匹配语义（`app/services/concept_filter.py`）：
  - 只执行 `enabled` 不为 `false` 且 `match` 非空的规则；
  - 同一条规则内 `codes` / `names` / `name_contains` / `name_regex` 任意一项命中即匹配（OR）；多条规则之间任意一条命中即移除（OR）；
  - `codes` 为概念代码精确匹配，`names` 为概念名称精确匹配，`name_contains` 为名称包含关键词（不区分大小写），`name_regex` 为正则 `re.search`。
- 执行流程（`scripts/apply_concept_filters.py`）：
  1. 读取对应 `{source}_filters.json`，提取启用规则；无规则或无命中时不做任何修改；
  2. 从 `{source}_sectors.csv` 删除命中概念行；
  3. 从 `{source}_concept_stocks.json` 的 `concepts` 删除命中概念；若映射文件含反向 `stocks`，同步从每只股票的 `concepts` 中移除命中概念并重算 `concept_count`；
  4. 重算 `concept_count`、`total_stock_links`、`stock_with_concept_count`、`stock_without_concept_count` 等统计字段，并写入 `filtering` 统计信息；
  5. 被移出的内容**不真正丢失**，而是合并保存到 `{source}_sectors_removed.csv` 与 `{source}_concept_stocks_removed.json`（多次运行会累积合并，不覆盖之前移出的概念）；
  6. 更新 `data/data_sources.csv` 中对应数据源的 `last_count`。
- 被删除文件结构（以开盘啦为例）：
  - `{source}_sectors_removed.csv`：被移出概念行，19 列结构同主文件；
  - `{source}_concept_stocks_removed.json`：顶层含 `source`、`source_name`、`source_url`、`removed_reason="filter_rules"`、`rules`（命中规则摘要）、`updated_at`、`removed_concept_count`、`removed_stock_link_count`、`affected_stock_count`、`concepts`（被删概念及完整成分股）、`stocks`（受影响股票及被删概念、`removed_concept_count`）。
- 同花顺内置 3 条规则当前结果（2026-12-17）：删除 `同花顺出海50`（50 只）、`同花顺漂亮100`（100 只）、`同花顺中特估100`（100 只）共 **3 个概念、250 条关系**，影响股票 **213 只**；主文件保留 **348 个概念、64503 条关系**；被删内容另存 `data/ths/ths_sectors_removed.csv` 与 `data/ths/ths_concept_stocks_removed.json`，`data_sources.csv` 中 `ths.last_count=348`。
- 通达信内置 4 条规则当前结果（2026-12-17）：删除 `通达信88`（88 只）、`含H股`（211 只）、`含B股`（71 只）、`含GDR`（23 只）共 **4 个概念、393 条关系**，影响股票 **366 只**；主文件保留 **265 个概念、41054 条关系**（全 A 股 5587 只，有概念 5380 只、无概念 207 只）；被删内容另存 `data/tdx/tdx_sectors_removed.csv` 与 `data/tdx/tdx_concept_stocks_removed.json`，`data_sources.csv` 中 `tdx.last_count=265`。
- 开盘啦内置 `region` 规则内容与当前结果：
  - 规则来源：开盘啦官方地域板块（`RealRankingInfo`，`c=ZhiShuRanking`，`ZSType=6`，共 50 个）中出现在 717 个概念里的 27 个代码 + 补充的 5 个省/市/自贸区概念（`801651 湖南`、`801860 成都市`、`801886 杭州`、`801363 黑龙江自贸区`、`801427 福建自贸区`），共 **32 个**；规则中同时列出这 32 个代码和名称；
  - 删除概念 **32 个**、概念-股票关系 **5969 条**、影响股票 **4171 只**（每只仍保留其他概念，无股票因清洗变为无概念）；
  - 剩余概念 **685 个**、概念-股票关系 **84558 条**、全 A 股 5577 只（有概念 5576、无概念 1 仍为 `300899 上海凯鑫`）；
  - 被删除地域概念示例：`801457 武汉`、`801211 新疆`、`801651 湖南`、`801740 上海市`、`801751 广东省`、`801132 粤港澳`、`801182 雄安新区`、`801606 成渝经济圈` 等；
  - 保留说明：`深圳国资`、`上海国资`、`湖北国资` 属于国资主题（非官方地域板块）；`一带一路`、`东数西算`、`乌克兰概念`、`中欧概念`、`东盟自贸区`、`香港牌照` 等属于跨区域政策/贸易/事件主题，未作为“专属某地”的地域概念删除。
- 复现与测试命令：

```powershell
# 依次处理三个数据源（ths 执行 3 条规则，tdx 执行 4 条规则，kaipanla 执行 region 规则）
python scripts/apply_concept_filters.py

# 只处理指定数据源
python scripts/apply_concept_filters.py --source kaipanla

# 只检查命中情况，不写任何文件
python scripts/apply_concept_filters.py --source kaipanla --dry-run
```

- 说明：被删除内容累计保存在 `*_removed` 文件中，主文件不会自动恢复已删除概念；如需从原始数据重新开始，先重新运行对应 `fetch_*` 脚本生成原始数据，再运行 `apply_concept_filters.py`。同花顺/通达信在临时目录用测试规则验证过：概念列表、映射 JSON、反向股票 `concepts`/`concept_count`、被删除文件均能同步正确更新。

#### 试错与修正（保留探索过程）

- 官网 `www.kaipanla.com`：仅下载落地页，抓取其全部 JS 分块未发现任何板块/概念接口，放弃网页方案；
- 题材库接口（`c=Theme`，`InfoSearch`/`InfoGet`，域名 `applhb`）：`InfoSearch` 在 `key=""` 时返回空列表、需关键词，`InfoGet` 需题材 ID（如 `397 AI安全`）；它是 App 内另一套“题材库”数据（带产业链子标签与入选理由），与个股所属概念板块不是同一套，未作为概念板块数据源；
- 概念成分股接口 `ZhiShuStockList_W8`（`apphis`）：`Token=0` 返回 `{"errcode":"1020","errmsg":"参数出错"}`，需要登录 Token，未采用；
- 板块列表接口 `RealRankingInfo`（`ZSType=7`）：可免登录分页取到 243 个活跃板块，但其中混有地域/行业且不完整（如 `801845 玻璃基板`、`801154 固态电池` 不在列表内），不能作为全部概念，未采用；
- 最终方案：`GetConceptJXBKw23` 公开免登录，单只股票返回其完整概念标签；遍历全 A 股后反向聚合即可得到完整概念集合与双向映射，全量 5577 只股票约 20 秒、0 失败；
- 参考了公开开源项目（`KPL-post`、`LowellLee/kpl`、`kaipanla-data-parser` 等）整理的接口参数，所有接口均在本机实际请求验证。

#### 使用方式

```powershell
# 获取开盘啦全部概念板块并保存到 data/kaipanla/kaipanla_sectors.csv、更新 data/data_sources.csv
python scripts/fetch_kaipanla_sectors.py

# 只获取不保存
python scripts/fetch_kaipanla_sectors.py --no-save

# 抓取全部概念 + 全 A 股所属概念映射，保存到 data/kaipanla/kaipanla_concept_stocks.json
python scripts/fetch_kaipanla_concept_stocks.py

# 指定并发数、超时与重试次数，或只抓取不写文件
python scripts/fetch_kaipanla_concept_stocks.py --workers 16 --timeout 10 --retries 3 --no-save
```

## 5. 概念列表接口（供概念关联网页使用）

前端“概念关联网页”（`frontend/src/pages/ConceptBoard.tsx`）通过以下接口读取三个数据源筛选后的概念列表：

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/v1/concepts/sources` | 按“同花顺 → 通达信 → 开盘啦”固定顺序返回三组概念 |

实现位置：

- 路由：`app/api/v1/routes/concepts.py`（由 `app/api/v1/router.py` 以 `/concepts` 前缀挂载）；
- 服务：`app/services/concept_service.py` 的 `ConceptService.list_sources()`；
- 模型：`app/schemas/concept.py` 的 `ConceptItem`、`ConceptSourceGroup`、`ConceptSourcesResponse`；
- 数据读取：复用 `FileStore.load_sectors(source_id)`，直接读取筛选后的主文件：
  - `data/ths/ths_sectors.csv` → 348 个概念（同花顺）
  - `data/tdx/tdx_sectors.csv` → 265 个概念（通达信）
  - `data/kaipanla/kaipanla_sectors.csv` → 685 个概念（开盘啦）

响应字段：`sources` 为数组，每项包含 `source`（数据源标识）、`source_name`（显示名：同花顺 / 通达信 / 开盘啦）、`count`（概念数量）、`concepts`（`[{code, name}]`）。接口只读取筛选后的主文件，因此不会返回被 `*_filters.json` 规则删除的概念。

示例请求：

```bash
curl http://localhost:8000/api/v1/concepts/sources
```

页面目的、需求、设计思考与交互验证详见 [docs/CONCEPT_BOARD.md](../docs/CONCEPT_BOARD.md)。

## 6. 目录结构

```text
backend/
├─ requirements.txt
├─ .env.example
├─ data/                         # 数据库文件（公共文件在根，数据源文件按来源分目录）
│  ├─ data_sources.csv           # 数据源信息
│  ├─ stocks.csv                 # 个股信息
│  ├─ ths/                       # 同花顺
│  │  ├─ ths_sectors.csv         # 同花顺概念板块信息（清洗后 348 条）
│  │  ├─ ths_sectors_removed.csv # 被移出的 3 个概念行
│  │  ├─ ths_concept_stocks.json # 同花顺概念 → 股票代码/名称（已清洗）
│  │  ├─ ths_concept_stocks_removed.json # 被移出的 3 个概念与受影响股票
│  │  └─ ths_filters.json        # 同花顺概念筛选规则（内置 3 条规则）
│  ├─ tdx/                       # 通达信
│  │  ├─ tdx_sectors.csv         # 通达信概念板块信息（清洗后 265 条）
│  │  ├─ tdx_sectors_removed.csv # 被移出的 4 个概念行
│  │  ├─ tdx_concept_stocks.json # 通达信概念 ↔ 全 A 股映射（已清洗）
│  │  ├─ tdx_concept_stocks_removed.json # 被移出的 4 个概念与受影响股票
│  │  └─ tdx_filters.json        # 通达信概念筛选规则（内置 4 条规则）
│  └─ kaipanla/                  # 开盘啦/开盘红
│     ├─ kaipanla_sectors.csv    # 开盘啦概念板块信息（清洗后 685 条）
│     ├─ kaipanla_sectors_removed.csv # 被删除的 32 个地域概念行
│     ├─ kaipanla_concept_stocks.json # 开盘啦概念 ↔ 全 A 股映射（已清洗地域概念）
│     ├─ kaipanla_concept_stocks_removed.json # 被删除的地域概念与受影响股票
│     └─ kaipanla_filters.json   # 开盘啦概念筛选规则（内置 region 规则）
├─ scripts/
│  ├─ test_sector_sources.py           # 三个板块数据源测试程序
│  ├─ fetch_ths_sectors.py             # 同花顺板块获取并保存程序
│  ├─ fetch_ths_concept_stocks.py      # 同花顺概念成分股抓取并保存 JSON
│  ├─ fetch_tdx_sectors.py             # 通达信概念板块获取并保存程序
│  ├─ fetch_tdx_concept_stocks.py      # 通达信概念与全 A 股映射抓取并保存 JSON
│  ├─ fetch_kaipanla_sectors.py        # 开盘啦概念板块获取并保存程序
│  ├─ fetch_kaipanla_concept_stocks.py # 开盘啦概念与全 A 股映射抓取并保存 JSON
│  └─ apply_concept_filters.py         # 按规则文件执行概念筛选/清洗（通用）
└─ app/
   ├─ main.py                    # FastAPI 入口
   ├─ core/config.py             # 配置
   ├─ api/v1/routes/stocks.py    # 示例行情接口
   ├─ api/v1/routes/concepts.py  # 概念列表接口（/api/v1/concepts/sources）
   ├─ schemas/                   # Pydantic 模型（stock.py / concept.py）
   ├─ services/                  # 业务层
   │  ├─ concept_service.py      # 三源筛选后概念列表读取（供概念关联网页）
   │  └─ concept_filter.py       # 概念筛选规则加载、匹配与清洗执行（三数据源通用）
   ├─ storage/file_store.py      # CSV 文件数据库读写
   └─ data_sources/
      ├─ base.py / mock_source.py
      └─ sector/                 # 板块数据源
         ├─ base.py              # SectorInfo 与数据源抽象
         ├─ ths.py               # 同花顺概念板块列表（已实现）
         ├─ ths_stocks.py        # 同花顺概念成分股（代码+名称）
         ├─ tdx.py               # 通达信概念板块列表（已实现，含 TDX 协议客户端）
         ├─ tdx_stocks.py        # 通达信全 A 股列表与概念映射（已实现）
         └─ kaipanla.py          # 开盘啦/开盘红概念板块与全 A 股映射（已实现）
```
