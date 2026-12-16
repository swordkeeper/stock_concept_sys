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

- **数据来源网页：https://q.10jqka.com.cn/gn/**（同花顺概念板块页面）。同花顺的板块信息今后统一从该网页获取，获取内容为该网页列出的全部概念板块（含概念代码、名称、涨跌幅、指数、资金流入/流出/净额、成分股数量、领涨股等）。
- 网页数据获取方式：
  - 直接抓取 `https://q.10jqka.com.cn/gn/`：解析页面内嵌的 `gnSection`（概念代码、同花顺指数代码、涨跌幅、资金净流入等）和首页表格（上市日期、驱动事件、龙头股、成分股数量）。
  - 该网页列表共 39 页、每页 10 条，共 390 个概念板块；匿名访问第 6 页起会被跳转到登录页。为保证"不重不漏"，完整概念清单同时取自同花顺数据中心的概念资金流列表（`https://data.10jqka.com.cn/funds/gnzjl/`，8 页共 387 条），再与 `gnSection` 中的概念合并去重，最终得到全部 390 个概念板块。
- 校验结果：390 条、代码无重复、名称无重复、无空名称；`gnSection` 的 294 个概念及该网页前 5 页的 50 个概念全部包含在内，总数与网页 39 页 × 10 条一致。

## 4. 使用方式

在 `backend` 目录下、激活虚拟环境后运行：

```powershell
# 测试三个板块数据源（同花顺已实现，通达信 / 开盘啦预留）
python scripts/test_sector_sources.py

# 只测试同花顺
python scripts/test_sector_sources.py --source ths

# 获取同花顺板块信息并保存到 data/sectors.csv、更新 data/data_sources.csv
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
