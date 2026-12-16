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

数据库就是 `backend/data/` 下三个 CSV 文件（UTF-8 带 BOM，可直接用 Excel / 记事本打开）：

| 文件 | 类别 | 说明 |
| --- | --- | --- |
| `data/data_sources.csv` | 数据源信息 | 登记数据源、状态、来源网址、最近获取时间/条数/错误 |
| `data/stocks.csv` | 个股信息 | 预留，待个股数据源接入后写入 |
| `data/sectors.csv` | 板块信息 | 各数据源最近一次获取到的板块数据 |

## 3. 板块数据源

板块数据源代码位于 `app/data_sources/sector/`：

| 模块 | 数据源 | 状态 | 来源网页 |
| --- | --- | --- | --- |
| `ths.py` | 同花顺 | 已实现 | **https://q.10jqka.com.cn/gn/** |
| `tdx.py` | 通达信 | 预留（未实现） | 待补充 |
| `kaipanla.py` | 开盘啦/开盘红 | 预留（未实现） | 待补充 |

### 同花顺数据源说明

- **数据来源网页：https://q.10jqka.com.cn/gn/**。
- 获取内容：只抓取该网页首页分类区（`div.category`）按字母/数字分组列出的**全部概念板块名称**，即 `A~E`、`F~J`、`K~O`、`P~T`、`U~Z`、`数字` 六组链接，每个板块包含概念代码、概念名称、所属分组和详情页地址。不抓取具体板块的成分股，也不抓取个股所属板块。
- 解析方式：使用 Python 标准库 `urllib` + `HTMLParser` 直接解析首页 HTML 中的 `span.cate_letter` 分组与 `div.cate_items` 下的概念链接，单次请求即可拿全，无需翻页。
- 当前结果：共 **351 个概念板块**（`A~E` 58、`F~J` 81、`K~O` 35、`P~T` 79、`U~Z` 95、`数字` 3），代码、名称均无重复无遗漏，与网页首页分组列表一一对应。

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

- 入口：概念详情页 `https://q.10jqka.com.cn/gn/detail/code/{概念代码}/`（即首页概念分组链接指向的页面），翻页地址为 `https://q.10jqka.com.cn/gn/detail/code/{概念代码}/page/{页码}/`。
- 只解析概念详情页主表格 `table.m-table.m-pager-table` 的股票代码、名称两列，忽略价格、涨跌幅等行情字段；按 `page_info` 的 `当前页/总页数` 从第 1 页翻到最后一页。
- 输出文件：**`backend/data/concept_stocks.json`**，单个 JSON 文件，按概念保存 `code`（概念代码）、`name`（概念名称）、`total_pages`、`fetched_pages`、`complete`、`error`、`stock_count`、`stocks: [{code, name}]`。
- 同花顺访问限制：匿名访问每个概念详情页只开放前 5 页（50 只股票），第 6 页起会强制跳转登录页（已用真实浏览器逐页点击 + 直接请求双重验证）。要抓全 351 个概念的所有股票，需在同花顺网页登录后把浏览器请求里的 Cookie 写入环境变量 `THS_COOKIE`（或传 `--cookie`），程序会自动携带 Cookie 翻完所有页：

```powershell
$env:THS_COOKIE = "你的同花顺登录 Cookie"
python scripts/fetch_ths_concept_stocks.py
```

未提供 Cookie 时脚本仍可运行：能完整抓取总页数 ≤ 5 的概念，页数 > 5 的概念只保存前 5 页并在 JSON 中标记 `complete: false` 和 `error`。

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
