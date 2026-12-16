# TASK-001：项目初始化与前后端架构搭建

## 基本信息

| 字段 | 内容 |
| --- | --- |
| 编号 | TASK-001 |
| 日期 | 2026-12-16 |
| 发起人 | 用户 |
| 状态 | 已完成 |
| 关联提交 | `2dbe24c` `chore: bootstrap project structure and AI docs`（及后续文档补记提交） |

## 需求描述

> 写一下这个项目的 AI。这个项目需要被上传到 Git 上，`git` 地址已经建立好了。这个项目的作用是用于辅助炒股的项。请建立一个完整的前端和后端组织架构，并在说明文档里写明它和这个项目的关联。每次 AI 新发布的任务也好，命令也好，都要被记录在相应的文档上。任何通过 AI 操作你这个项目的任务、需求和解决方案，以及 AI 找到解决方案、生成类似代码等详细步骤的过程，都要记录在案。无论何时只要有 AI 操作，你的任务需求、解决方案和大致的结果描述都要被记录在文档中。

## 背景与约束

- 背景：仓库为空，仅有 `.git`，需要从零建立可运行的股票辅助系统骨架。
- 系统定位：行情观察、概念追踪、辅助决策；不接真实交易、不输出诱导性投资建议。
- 约束：每次 AI 操作必须留下任务记录与命令记录；文档使用中文。

## 解决方案

- **后端选型 FastAPI**：股票数据生态以 Python 为主，FastAPI 适合快速暴露 REST 接口并自动生成文档。
  - 分层：`api/v1/routes`（路由）→ `services`（业务）→ `data_sources`（行情数据源抽象）。
  - 先用 `MockMarketDataSource` 提供示例行情，后续接入真实数据源只需实现 `MarketDataSource` 接口并替换注入。
- **前端选型 Vite + React + TypeScript**：轻量、类型安全，适合行情看板类界面。
  - 分层：`api`（请求封装）→ `hooks`（数据逻辑）→ `components`（展示组件）→ `pages`（页面）。
  - 开发环境通过 Vite 代理 `/api` 到后端 `http://localhost:8000`，避免跨域配置分散。
- **AI 文档体系**：根目录 `AGENTS.md` 作为强制入口规范，`docs/ai/` 存放任务索引、命令台账、任务记录与模板；`docs/ARCHITECTURE.md` 与根 `README.md` 明确指向该体系，说明其与项目的关联。
- **备选方案**：曾考虑 Flask（更简单但缺少自动校验与异步支持）与 Vue（团队无既有偏好，React + TS 更通用），均被放弃。

## 详细步骤

1. **探索仓库**：执行 `Get-ChildItem -Force` 与 `git log`，确认只有 `.git` 目录、无任何提交，决定全新搭建。
2. **规划目录**：顶层划分 `backend/`、`frontend/`、`docs/`，根目录放 `AGENTS.md`、`README.md`、`.gitignore`。
3. **搭建后端**：
   - `backend/requirements.txt`：fastapi、uvicorn、pydantic-settings。
   - `backend/app/core/config.py`：基于 pydantic-settings 的配置与环境变量加载。
   - `backend/app/main.py`：创建 FastAPI 实例、配置 CORS、挂载 `/api/v1` 路由与 `/health`。
   - `backend/app/api/v1/router.py`、`routes/stocks.py`：提供 `GET /api/v1/stocks/quotes` 与 `GET /api/v1/stocks/{symbol}/quote`。
   - `backend/app/schemas/stock.py`：`StockQuote` 响应模型。
   - `backend/app/services/stock_service.py`：业务层，持有数据源实例。
   - `backend/app/data_sources/base.py`、`mock_source.py`：数据源抽象与内存示例数据。
   - `backend/.env.example`：环境变量样例。
4. **搭建前端**：
   - `frontend/package.json`、`vite.config.ts`、`tsconfig.json`、`index.html`：Vite + React + TS 工程配置，配置 `/api` 代理。
   - `frontend/src/types/stock.ts`：与后端一致的类型定义。
   - `frontend/src/api/client.ts`、`stocks.ts`：通用请求封装与行情接口。
   - `frontend/src/hooks/useQuotes.ts`：加载行情状态（loading/error/data）。
   - `frontend/src/components/StockCard.tsx`、`pages/Dashboard.tsx`、`App.tsx`、`styles/index.css`：行情卡片与看板页面。
5. **编写 AI 文档体系**：
   - `AGENTS.md`：AI 入口规则、强制记录三步法、目录结构与开发约定。
   - `docs/ai/README.md`：体系说明、与项目运行时层/过程层的关联图、记录流程。
   - `docs/ai/TASKS.md`、`docs/ai/COMMANDS.md`：任务索引与命令台账。
   - `docs/ai/templates/task-record.md` 与 `docs/ai/tasks/TASK-000、TASK-001`。
   - 补记 TASK-000（Git 初始化）使记录完整。
6. **编写项目说明**：根 `README.md`（项目简介、技术栈、快速开始、文档导航）与 `docs/ARCHITECTURE.md`（前后端结构、数据流、模块职责、AI 文档层关联）。
7. **验证**：检查本机运行时，发现 Python 未安装，无法执行后端运行检查；使用 Node v26.15.0 安装前端依赖并运行 `npm run build`，`tsc -b && vite build` 通过（36 modules transformed）。
8. **提交**：首次提交因未配置 Git 身份失败；在仓库级设置 `user.name=swordkeeper`、`user.email=swordkeeper@users.noreply.github.com`，并将构建缓存 `frontend/tsconfig.tsbuildinfo` 加入 `.gitignore` 后，成功提交 `2dbe24c`。
9. **推送**：执行 `git push -u origin main`，成功推送至 `https://github.com/swordkeeper/stock_concept_sys.git`。

## 结果描述

- 产出完整的前后端骨架与 AI 记录体系。
- 前端已通过类型检查与生产构建，看板页面可编译运行。
- 后端代码结构完整，但本机缺少 Python 环境，尚未做运行时验证（见遗留问题）。
- 所有 AI 操作均登记在 `docs/ai/` 中。
- 提交 `2dbe24c` 已推送至远程 `main` 分支。

## 遗留问题 / 后续建议

- 本机未安装 Python，需安装 Python 3.11+ 后按 `README.md` 启动后端并验证接口。
- `MockMarketDataSource` 为示例数据，需接入真实行情数据源。
- 尚未加入数据库、用户认证、概念板块与自选股功能。
- 尚未配置测试与 CI。
