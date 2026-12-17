# TASK-008：拉取仓库、完整阅读项目并准备开始后续任务

## 基本信息

| 字段 | 内容 |
| --- | --- |
| 编号 | TASK-008 |
| 日期 | 2026-12-17 |
| 发起人 | 用户 |
| 状态 | 已完成 |
| 关联提交 | 无（仅新增本记录，未提交） |

## 需求描述

> https://github.com/swordkeeper/stock_concept_sys git init 后 ，从这个地方拉下来
>
> 仔细阅读本项目。并准备开始我们的任务

## 背景与约束

- 背景：在新机器的工作目录 `e:\stock_concept_sys` 中从远程仓库拉取项目，随后通读全部代码、数据与 AI 文档，为后续任务做准备。
- 约束：遵循 `AGENTS.md`，本次操作需留下任务记录、索引与命令台账；未经授权不执行 `git commit` / `git push`；只读阅读不修改运行时代码与数据。

## 解决方案

- 选型：`git init -b main` + 绑定 `origin` + `git pull origin main`；由于本机无法直连 GitHub，改用系统代理 `http://127.0.0.1:17891` 访问远程。
- 思路：先确认远程可访问，再拉取；拉取后设置本地分支跟踪并配置仓库级代理；随后逐一阅读根文档、`docs/`、`backend/`、`frontend/` 与 `backend/data/` 数据文件。
- 取舍与备选方案：沙箱内与关闭沙箱直连 GitHub 均失败（Connection reset / 超时），改为读取 Windows 系统代理设置后通过 `git -c http.proxy=...` 临时指定代理，成功后再写入本仓库 git 配置。

## 详细步骤

1. 探索过程：
   - 检查 `e:\stock_concept_sys` 为空目录且非 git 仓库；
   - 执行 `git init -b main` 并添加远程 `origin`，直连 `git ls-remote` 失败（Connection was reset / 443 超时）；
   - 查询注册表发现系统代理 `127.0.0.1:17891`，通过代理 `ls-remote` 成功（`HEAD -> main`，`1fe288d`）；
   - 通过代理执行 `git pull origin main`，拉取全部文件（最近提交 `1fe288d 获取同花顺数据源`）；
   - 设置 `main` 跟踪 `origin/main`，并将 `http.proxy` / `https.proxy` 写入本仓库 git 配置。
2. 阅读范围：
   - 根文档：`AGENTS.md`、`README.md`、`.gitignore`；
   - AI 文档：`docs/ai/README.md`、`docs/ai/TASKS.md`、`docs/ai/COMMANDS.md`、`docs/ai/templates/task-record.md`、`docs/ai/tasks/TASK-007-document-ths-methods.md`；
   - 架构与后端说明：`docs/ARCHITECTURE.md`、`backend/README.md`；
   - 后端代码：`app/main.py`、`app/core/config.py`、`app/api/v1/router.py`、`app/api/v1/routes/stocks.py`、`app/services/stock_service.py`、`app/schemas/stock.py`、`app/storage/file_store.py`、`app/data_sources/base.py`、`mock_source.py`、`sector/` 下全部模块、`scripts/` 下全部脚本、`requirements.txt`、`.env.example`；
   - 前端代码：`index.html`、`package.json`、`vite.config.ts`、`src/main.tsx`、`App.tsx`、`pages/Dashboard.tsx`、`components/StockCard.tsx`、`hooks/useQuotes.ts`、`api/client.ts`、`api/stocks.ts`、`types/stock.ts`、`styles/index.css`；
   - 数据文件概览：`backend/data/data_sources.csv`、`stocks.csv`、`sectors.csv` 表头与样例行、`concept_stocks.json` 头部；
   - 运行环境：本机可用 Python 为 `E:\anaconda3\python.exe`（3.13.5），另有 `uv`；`node` / `npm` 不在 PATH 中，未找到 Node 安装。
3. 试错与修正：
   - 直连 GitHub 失败 → 改用系统代理；
   - 沙箱内网络受限 → 对需要联网的 git 命令关闭沙箱执行。
4. 生成/修改的文件：
   - `docs/ai/tasks/TASK-008-read-project-and-prepare.md`（本文件）
   - `docs/ai/TASKS.md`（追加索引）
   - `docs/ai/COMMANDS.md`（追加命令台账）

## 结果描述

- 实际产出：仓库已拉取至最新 `1fe288d`；完成项目全量阅读；补充本任务记录、索引与命令台账。
- 验证方式与结论：`git status -sb` 显示 `## main...origin/main` 且工作区干净（记录写入前）；文件清单、文档与代码均已逐一读取确认。

## 项目现状摘要（供后续任务参考）

- 后端：FastAPI 分层 `api -> services -> data_sources`，当前行情接口为示例数据 `MockMarketDataSource`；文件型数据库为 `backend/data/` 下 `data_sources.csv`、`stocks.csv`（空表头）、`sectors.csv`（351 条同花顺概念）、`concept_stocks.json`（351 概念 / 64753 条关系）。
- 板块数据源：`ths.py`（同花顺概念列表，来源 `https://q.10jqka.com.cn/gn/`）已实现；`ths_stocks.py`（概念成分股，详情页 `clid` + blockrank 接口）已实现；`tdx.py`、`kaipanla.py` 预留未实现。
- 前端：Vite + React 18 + TS，仅一个展示示例行情的 Dashboard（`useQuotes` → `/api/v1/stocks/quotes`），`/api` 代理到 `http://localhost:8000`；尚未接入概念/板块数据接口与页面。
- 环境提示：本机 Python 使用 `E:\anaconda3\python.exe`（3.13.5），`backend/.venv` 尚未创建；`node`/`npm` 当前不在 PATH，前端构建前需先确认 Node 环境。

## 遗留问题 / 后续建议

- 等待用户明确下一项任务目标（如接入概念/板块接口与前端页面、实现通达信/开盘啦数据源、接入真实行情等）。
- 本次记录尚未提交；待用户授权后再执行 `git add` / `git commit` / `git push`。
