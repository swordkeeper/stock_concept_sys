# stock_concept_sys · 股票概念辅助系统

面向个人研究的股票辅助工具，提供**行情观察、概念追踪、辅助决策**能力。本项目仅用于学习与研究，不接入真实交易，不构成投资建议。

## 技术栈

| 层 | 技术 |
| --- | --- |
| 前端 | Vite + React 18 + TypeScript |
| 后端 | Python 3.11+ / FastAPI / Uvicorn / pydantic-settings |
| 通信 | REST，`/api/v1`，开发环境由 Vite 代理 |

## 目录结构

```text
stock_concept_sys/
├─ AGENTS.md               # AI 协作规范（任何 AI 操作必读）
├─ README.md               # 本文件
├─ docs/
│  ├─ ARCHITECTURE.md      # 前后端架构说明
│  ├─ CONCEPT_FILTER.md    # 概念筛选（Filter）功能说明
│  ├─ CONCEPT_BOARD.md     # 概念关联网页说明（目的、需求、设计思考与实现）
│  └─ ai/                  # AI 任务、命令与过程记录
│     ├─ README.md
│     ├─ TASKS.md
│     ├─ COMMANDS.md
│     ├─ tasks/
│     └─ templates/
├─ backend/
│  ├─ requirements.txt
│  ├─ .env.example
│  ├─ data/                # 文件型数据库（CSV）
│  │  ├─ data_sources.csv  # 数据源信息（同花顺/通达信/开盘啦）
│  │  ├─ stocks.csv        # 个股信息（预留）
│  │  ├─ ths/              # 同花顺
│  │  │  ├─ ths_sectors.csv         # 同花顺板块信息（清洗后 348 条）
│  │  │  ├─ ths_sectors_removed.csv # 被移出的 3 个概念行
│  │  │  ├─ ths_concept_stocks.json # 同花顺概念 → 股票代码/名称（已清洗）
│  │  │  ├─ ths_concept_stocks_removed.json # 被移出的 3 个概念与受影响股票
│  │  │  └─ ths_filters.json        # 同花顺筛选规则（内置 3 条规则）
│  │  ├─ tdx/              # 通达信
│  │  │  ├─ tdx_sectors.csv         # 通达信板块信息（清洗后 265 条）
│  │  │  ├─ tdx_sectors_removed.csv # 被移出的 4 个概念行
│  │  │  ├─ tdx_concept_stocks.json # 通达信概念 ↔ 全 A 股映射（已清洗）
│  │  │  ├─ tdx_concept_stocks_removed.json # 被移出的 4 个概念与受影响股票
│  │  │  └─ tdx_filters.json        # 通达信筛选规则（内置 4 条规则）
│  │  └─ kaipanla/         # 开盘啦/开盘红
│  │     ├─ kaipanla_sectors.csv    # 开盘啦概念板块信息（清洗后 685 条）
│  │     ├─ kaipanla_sectors_removed.csv # 被删除的 32 个地域概念行
│  │     ├─ kaipanla_concept_stocks.json # 开盘啦概念 ↔ 全 A 股映射（已清洗地域概念）
│  │     ├─ kaipanla_concept_stocks_removed.json # 被删除的地域概念与受影响股票
│  │     └─ kaipanla_filters.json   # 开盘啦筛选规则（内置 region 规则）
│  ├─ scripts/
│  │  ├─ test_sector_sources.py       # 三个板块数据源测试程序
│  │  ├─ fetch_ths_sectors.py         # 同花顺板块获取并保存
│  │  ├─ fetch_ths_concept_stocks.py  # 同花顺概念成分股抓取并保存 JSON
│  │  ├─ fetch_tdx_sectors.py         # 通达信概念板块获取并保存
│  │  ├─ fetch_tdx_concept_stocks.py  # 通达信概念与全 A 股映射抓取并保存 JSON
│  │  ├─ fetch_kaipanla_sectors.py    # 开盘啦概念板块获取并保存
│  │  ├─ fetch_kaipanla_concept_stocks.py # 开盘啦概念与全 A 股映射抓取并保存 JSON
│  │  └─ apply_concept_filters.py     # 按规则文件执行概念筛选/清洗（通用）
│  └─ app/
│     ├─ main.py           # 应用入口、CORS、/health
│     ├─ core/config.py    # 配置
│     ├─ api/v1/           # 路由层
│     ├─ schemas/          # Pydantic 模型
│     ├─ services/         # 业务层
│     ├─ storage/          # 文件型数据库读写
│     └─ data_sources/     # 数据源获取
│        ├─ base.py / mock_source.py
│        └─ sector/        # 板块数据源：ths（同花顺）/ tdx（通达信）/ kaipanla（开盘啦/开盘红）
└─ frontend/
   ├─ package.json
   ├─ vite.config.ts
   ├─ index.html
   └─ src/
      ├─ main.tsx / App.tsx
      ├─ api/              # 请求封装
      ├─ hooks/            # 数据逻辑
      ├─ components/       # 展示组件
      ├─ pages/            # 页面
      ├─ types/            # 类型定义
      └─ styles/           # 样式
```

## 快速开始

### 后端

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

- 健康检查：`http://localhost:8000/health`
- 行情列表：`http://localhost:8000/api/v1/stocks/quotes`
- 接口文档：`http://localhost:8000/docs`

### 板块数据获取（后端脚本）

后端使用说明详见 [backend/README.md](backend/README.md)。

- 同花顺板块数据来源网页：**https://q.10jqka.com.cn/gn/**（同花顺今后统一从该网页获取板块信息）。
- 在 `backend` 目录下、激活虚拟环境后运行：

```powershell
# 测试三个板块数据源（同花顺 / 通达信 / 开盘啦/开盘红）
python scripts/test_sector_sources.py

# 获取同花顺板块数据并保存到 backend/data/ths/ths_sectors.csv
python scripts/fetch_ths_sectors.py

# 抓取所有概念下所有股票（代码+名称），保存到 backend/data/ths/ths_concept_stocks.json
python scripts/fetch_ths_concept_stocks.py

# 获取通达信全部概念板块并保存到 backend/data/tdx/tdx_sectors.csv
python scripts/fetch_tdx_sectors.py

# 抓取通达信全部概念 + 全 A 股所属概念映射，保存到 backend/data/tdx/tdx_concept_stocks.json
python scripts/fetch_tdx_concept_stocks.py

# 获取开盘啦全部概念板块并保存到 backend/data/kaipanla/kaipanla_sectors.csv
python scripts/fetch_kaipanla_sectors.py

# 抓取开盘啦全部概念 + 全 A 股所属概念映射，保存到 backend/data/kaipanla/kaipanla_concept_stocks.json
python scripts/fetch_kaipanla_concept_stocks.py

# 按规则文件执行概念筛选/清洗（同花顺 / 通达信 / 开盘啦通用）
python scripts/apply_concept_filters.py

# 只处理指定数据源，或只检查命中不写文件
python scripts/apply_concept_filters.py --source kaipanla
python scripts/apply_concept_filters.py --source kaipanla --dry-run
```

- 同花顺：已实现，解析该网页首页按 `A~E / F~J / K~O / P~T / U~Z / 数字` 分组列出的全部 351 个概念板块（仅板块类型列表，不含成分股），结果写入 `data/ths/ths_sectors.csv` 并更新 `data/data_sources.csv`。经 `ths_filters.json` 的 3 条规则删除 `同花顺出海50`、`同花顺漂亮100`、`同花顺中特估100` 后，主文件保留 **348 个概念、64503 条关系**；被移出内容另存为 `data/ths/ths_sectors_removed.csv` 与 `data/ths/ths_concept_stocks_removed.json`（3 个概念、250 条关系、213 只受影响股票）。
- 同花顺概念成分股：已实现，通过概念详情页的 `clid`（概念指数代码）调用同花顺公开板块排行接口 `http://d.10jqka.com.cn/v2/blockrank/{指数代码}/8/d{数量}.js`，一次获取每个概念的全部成分股代码和名称，保存为单个 JSON 文件 `backend/data/ths/ths_concept_stocks.json`；原始抓取 351 个概念、64753 条概念-股票关系，经 `ths_filters.json` 清洗后保留 348 个概念、64503 条关系，无需登录。
- 通达信：已实现，通过通达信行情服务器 TCP 协议（默认端口 7709，免费、无需登录）下载板块文件 `block_gn.dat`，获取全部 269 个概念板块及成分股代码，写入 `data/tdx/tdx_sectors.csv` 并更新 `data/data_sources.csv`；同时获取沪、深、北三个市场的全部 A 股（5587 只：上证 2319、深证 2907、北证 361），与概念成分股对齐后保存为 `backend/data/tdx/tdx_concept_stocks.json`（概念 → 成分股、股票 → 所属概念双向映射，共 41447 条关系）。经 `tdx_filters.json` 的 4 条规则删除 `通达信88`、`含H股`、`含B股`、`含GDR` 后，主文件保留 **265 个概念、41054 条关系**；被移出内容另存为 `data/tdx/tdx_sectors_removed.csv` 与 `data/tdx/tdx_concept_stocks_removed.json`（4 个概念、393 条关系、366 只受影响股票）。详见 [backend/README.md](backend/README.md)。
- 开盘啦/开盘红：已实现，通过开盘啦 App 公开 HTTP 接口（免费、无需登录、无需 Token）：先取全市场 A 股清单 `GetInterviewsByDateStock`（5577 只：上证 2314、深证 2904、北证 359），再逐只查询个股 F10 概念题材 `GetConceptJXBKw23`，反向聚合得到 717 个概念、90527 条概念-股票关系。经筛选规则文件 `kaipanla_filters.json` 的 `region` 规则删除 32 个地域类概念（如 武汉、新疆、湖南、上海市、广东省、粤港澳、雄安新区、天津自贸区 等）后，`kaipanla_sectors.csv` 与 `kaipanla_concept_stocks.json` 保留 **685 个概念、84558 条关系**；被删除内容另存为 `kaipanla_sectors_removed.csv` 与 `kaipanla_concept_stocks_removed.json`（32 个概念、5969 条关系、4171 只受影响股票）。详见 [backend/README.md](backend/README.md)。
- 概念筛选规则文件：`ths_filters.json`（同花顺）内置 3 条规则（删除 同花顺出海50、同花顺漂亮100、同花顺中特估100）；`tdx_filters.json`（通达信）内置 4 条规则（删除 通达信88、含H股、含B股、含GDR）；`kaipanla_filters.json`（开盘啦）内置 `region` 规则。用户可向 `rules` 添加筛选条件（`codes` / `names` / `name_contains` / `name_regex`），运行 `scripts/apply_concept_filters.py` 即可按规则将命中概念及其股票关联从主文件移出并合并保存到 `{source}_sectors_removed.csv` 与 `{source}_concept_stocks_removed.json`。完整规则与扩展说明见 [docs/CONCEPT_FILTER.md](docs/CONCEPT_FILTER.md)。
- 板块数据文件按数据源分目录（`data/ths/`、`data/tdx/`、`data/kaipanla/`）并以数据源开头命名：`ths_sectors.csv`（同花顺）、`tdx_sectors.csv`（通达信）、`kaipanla_sectors.csv`（开盘啦）；映射文件同样带数据源前缀（`ths_concept_stocks.json`、`tdx_concept_stocks.json`、`kaipanla_concept_stocks.json`）；筛选规则文件为 `ths_filters.json`、`tdx_filters.json`、`kaipanla_filters.json`；被删内容另存为 `{source}_sectors_removed.csv`、`{source}_concept_stocks_removed.json`。

### 前端

```powershell
cd frontend
npm install
npm run dev
```

打开 `http://localhost:5173`，`/api` 请求会被代理到后端 `http://localhost:8000`。

当前主页面为**概念关联网页（概念板块对照视图）**：三列分别展示同花顺 / 通达信 / 开盘啦筛选后的概念（348 / 265 / 685），支持扁平气泡列内拖动排序、点击两列气泡手动生成曲线连线、线段悬停显示 `×` 标记并双击删除。页面目的、需求、设计思考与实现细节见 [docs/CONCEPT_BOARD.md](docs/CONCEPT_BOARD.md)。

## 文档导航

- [backend/README.md](backend/README.md)：后端使用说明（数据库 CSV 文件、板块数据源、概念列表接口与同花顺数据来源网页）。
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)：前后端分层、模块职责、数据流，以及 **AI 文档体系与本项目的关联**。
- [docs/CONCEPT_FILTER.md](docs/CONCEPT_FILTER.md)：概念筛选（Filter）规则、执行流程与被删文件说明。
- [docs/CONCEPT_BOARD.md](docs/CONCEPT_BOARD.md)：概念关联网页的目的、需求、设计思考、实现与验证。
- [AGENTS.md](AGENTS.md)：AI 协作规范，规定每次 AI 操作必须记录任务、命令、方案与结果。
- [docs/ai/README.md](docs/ai/README.md)：AI 文档体系说明与使用流程。
- [docs/ai/TASKS.md](docs/ai/TASKS.md)：AI 任务索引。
- [docs/ai/COMMANDS.md](docs/ai/COMMANDS.md)：AI 命令台账。

> 只要 AI 参与了本项目的任何操作，就必须按 `AGENTS.md` 在 `docs/ai/` 中留下记录。
