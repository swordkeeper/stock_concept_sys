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
│  │  ├─ ths_sectors.csv   # 同花顺板块信息（按数据源分文件）
│  │  ├─ tdx_sectors.csv   # 通达信板块信息（按数据源分文件，将来开盘啦为 kaipanla_sectors.csv）
│  │  ├─ ths_concept_stocks.json # 同花顺概念 → 股票代码/名称（脚本生成）
│  │  └─ tdx_concept_stocks.json # 通达信概念 ↔ 全 A 股映射（脚本生成）
│  ├─ scripts/
│  │  ├─ test_sector_sources.py       # 三个板块数据源测试程序
│  │  ├─ fetch_ths_sectors.py         # 同花顺板块获取并保存
│  │  ├─ fetch_ths_concept_stocks.py  # 同花顺概念成分股抓取并保存 JSON
│  │  ├─ fetch_tdx_sectors.py         # 通达信概念板块获取并保存
│  │  └─ fetch_tdx_concept_stocks.py  # 通达信概念与全 A 股映射抓取并保存 JSON
│  └─ app/
│     ├─ main.py           # 应用入口、CORS、/health
│     ├─ core/config.py    # 配置
│     ├─ api/v1/           # 路由层
│     ├─ schemas/          # Pydantic 模型
│     ├─ services/         # 业务层
│     ├─ storage/          # 文件型数据库读写
│     └─ data_sources/     # 数据源获取
│        ├─ base.py / mock_source.py
│        └─ sector/        # 板块数据源：ths（同花顺）/ tdx（通达信）/ kaipanla（预留）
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

# 获取同花顺板块数据并保存到 backend/data/ths_sectors.csv
python scripts/fetch_ths_sectors.py

# 抓取所有概念下所有股票（代码+名称），保存到 backend/data/ths_concept_stocks.json
python scripts/fetch_ths_concept_stocks.py

# 获取通达信全部概念板块并保存到 backend/data/tdx_sectors.csv
python scripts/fetch_tdx_sectors.py

# 抓取通达信全部概念 + 全 A 股所属概念映射，保存到 backend/data/tdx_concept_stocks.json
python scripts/fetch_tdx_concept_stocks.py
```

- 同花顺：已实现，解析该网页首页按 `A~E / F~J / K~O / P~T / U~Z / 数字` 分组列出的全部 351 个概念板块（仅板块类型列表，不含成分股），结果写入 `data/ths_sectors.csv` 并更新 `data/data_sources.csv`。
- 同花顺概念成分股：已实现，通过概念详情页的 `clid`（概念指数代码）调用同花顺公开板块排行接口 `http://d.10jqka.com.cn/v2/blockrank/{指数代码}/8/d{数量}.js`，一次获取每个概念的全部成分股代码和名称，保存为单个 JSON 文件 `backend/data/ths_concept_stocks.json`；共 351 个概念、64753 条概念-股票关系，无需登录。
- 通达信：已实现，通过通达信行情服务器 TCP 协议（默认端口 7709，免费、无需登录）下载板块文件 `block_gn.dat`，获取全部 269 个概念板块及成分股代码，写入 `data/tdx_sectors.csv` 并更新 `data/data_sources.csv`；同时获取沪、深、北三个市场的全部 A 股（5587 只：上证 2319、深证 2907、北证 361），与概念成分股对齐后保存为 `backend/data/tdx_concept_stocks.json`（概念 → 成分股、股票 → 所属概念双向映射，共 41447 条关系）。详见 [backend/README.md](backend/README.md)。
- 板块数据文件按数据源分开命名：`ths_sectors.csv`（同花顺）、`tdx_sectors.csv`（通达信），将来开盘啦对应 `kaipanla_sectors.csv`；映射文件同样带数据源前缀（`ths_concept_stocks.json`、`tdx_concept_stocks.json`）。
- 开盘啦/开盘红：已预留 `app/data_sources/sector/kaipanla.py` 位置，测试程序会标记为"预留（未实现）"。

### 前端

```powershell
cd frontend
npm install
npm run dev
```

打开 `http://localhost:5173`，`/api` 请求会被代理到后端 `http://localhost:8000`。

## 文档导航

- [backend/README.md](backend/README.md)：后端使用说明（数据库 CSV 文件、板块数据源与同花顺数据来源网页）。
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)：前后端分层、模块职责、数据流，以及 **AI 文档体系与本项目的关联**。
- [AGENTS.md](AGENTS.md)：AI 协作规范，规定每次 AI 操作必须记录任务、命令、方案与结果。
- [docs/ai/README.md](docs/ai/README.md)：AI 文档体系说明与使用流程。
- [docs/ai/TASKS.md](docs/ai/TASKS.md)：AI 任务索引。
- [docs/ai/COMMANDS.md](docs/ai/COMMANDS.md)：AI 命令台账。

> 只要 AI 参与了本项目的任何操作，就必须按 `AGENTS.md` 在 `docs/ai/` 中留下记录。
