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
```

## 5. 目录结构

```text
backend/
├─ requirements.txt
├─ .env.example
├─ data/                         # 文件型数据库（CSV）
├─ scripts/
│  ├─ test_sector_sources.py     # 三个板块数据源测试程序
│  └─ fetch_ths_sectors.py       # 同花顺板块获取并保存程序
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
         ├─ ths.py               # 同花顺（已实现）
         ├─ tdx.py               # 通达信（预留）
         └─ kaipanla.py          # 开盘啦/开盘红（预留）
```
