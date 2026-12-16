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

数据库就是 `backend/data/` 下三个 CSV 文件（UTF-8 带 BOM，可直接用 Excel / 记事本打开），另有脚本生成的一个概念成分股 JSON 文件：

| 文件 | 类别 | 说明 |
| --- | --- | --- |
| `data/data_sources.csv` | 数据源信息 | 登记数据源、状态、来源网址、最近获取时间/条数/错误 |
| `data/stocks.csv` | 个股信息 | 预留，待个股数据源接入后写入 |
| `data/sectors.csv` | 板块信息 | 各数据源最近一次获取到的板块数据 |
| `data/concept_stocks.json` | 概念成分股 | 同花顺概念 → 股票代码/名称，由 `fetch_ths_concept_stocks.py` 生成 |

## 3. 板块数据源

板块数据源代码位于 `app/data_sources/sector/`：

| 模块 | 数据源 | 状态 | 来源网页 |
| --- | --- | --- | --- |
| `ths.py` | 同花顺 | 已实现 | **https://q.10jqka.com.cn/gn/** |
| `tdx.py` | 通达信 | 预留（未实现） | 待补充 |
| `kaipanla.py` | 开盘啦/开盘红 | 预留（未实现） | 待补充 |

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
- 当前结果（2026-12-16 抓取）：共 **351 个概念板块**，分组数量：`A~E` 58、`F~J` 81、`K~O` 35、`P~T` 79、`U~Z` 95、`数字` 3；概念代码 351 个唯一、概念名称 351 个唯一、无空名称；与网页首页分组列表及人工截图逐项核对一致（逐项统计为 58+81+35+79+95+3=351）。
- 保存结果：
  - `scripts/fetch_ths_sectors.py` 调用 `ThsSectorDataSource.fetch_sectors()`；
  - `FileStore.save_sector_items()` 先删除 `data/sectors.csv` 中 `source=ths` 的旧行，再写入 351 条新行（`extras` 列保存 `{"group": 分组, "detail_url": 详情页地址}`，并写 `fetched_at`），同时更新 `data/data_sources.csv` 中 `ths` 的 `status=enabled`、`last_count=351`、`last_fetched_at`、清空 `last_error`。
- 复现命令：`python scripts/fetch_ths_sectors.py`（只测试不保存加 `--no-save`）。

## 4. 使用方式

在 `backend` 目录下、激活虚拟环境后运行：

```powershell
# 测试三个板块数据源（同花顺已实现，通达信 / 开盘啦预留）
python scripts/test_sector_sources.py

# 只测试同花顺
python scripts/test_sector_sources.py --source ths

# 获取同花顺概念板块列表并保存到 data/sectors.csv、更新 data/data_sources.csv
python scripts/fetch_ths_sectors.py

# 只获取不保存
python scripts/fetch_ths_sectors.py --no-save

# 抓取所有概念下的全部股票（仅代码和名称），保存为一个 JSON 文件
python scripts/fetch_ths_concept_stocks.py

# 只抓取单个概念（概念名或代码），不写文件
python scripts/fetch_ths_concept_stocks.py --concept 人工智能 --no-save
```

### 同花顺概念成分股（股票代码 + 名称）

目标：对 `sectors.csv` 里的 351 个同花顺概念，逐个获取该概念下**全部股票**，只保留股票代码和名称，保存为单个 JSON 文件。**全部使用同花顺公开数据，不需要登录、Cookie、验证码或第三方库。**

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

#### 输出 JSON 结构（`backend/data/concept_stocks.json`）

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
  - 概念代码与 `sectors.csv` 中 351 个同花顺概念完全一致（无缺无多）；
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

## 5. 目录结构

```text
backend/
├─ requirements.txt
├─ .env.example
├─ data/                         # 数据库文件
│  ├─ data_sources.csv           # 数据源信息
│  ├─ stocks.csv                 # 个股信息
│  ├─ sectors.csv                # 板块信息
│  └─ concept_stocks.json        # 同花顺概念 → 股票代码/名称（运行脚本生成）
├─ scripts/
│  ├─ test_sector_sources.py       # 三个板块数据源测试程序
│  ├─ fetch_ths_sectors.py         # 同花顺板块获取并保存程序
│  └─ fetch_ths_concept_stocks.py  # 同花顺概念成分股抓取并保存 JSON
└─ app/
   ├─ main.py                    # FastAPI 入口
   ├─ core/config.py             # 配置
   ├─ api/v1/routes/stocks.py    # 示例行情接口
   ├─ schemas/                   # Pydantic 模型
   ├─ services/                  # 业务层
   ├─ storage/file_store.py      # CSV 文件数据库读写
   └─ data_sources/
      ├─ base.py / mock_source.py
      └─ sector/                 # 板块数据源
         ├─ base.py              # SectorInfo 与数据源抽象
         ├─ ths.py               # 同花顺概念板块列表（已实现）
         ├─ ths_stocks.py        # 同花顺概念成分股（代码+名称）
         ├─ tdx.py               # 通达信（预留）
         └─ kaipanla.py          # 开盘啦/开盘红（预留）
```
