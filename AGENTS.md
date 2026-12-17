# AGENTS.md — 项目 AI 协作规范

本文件是任何 AI（及其操作者）进入本项目时的**唯一入口规则**。只要 AI 对本仓库执行了操作——无论大小、无论是否修改代码、无论成功或失败——都必须按本规范留下可追溯的记录。

## 1. 项目与 AI 文档体系的关联

- 本项目是**股票概念辅助系统**（行情观察、概念追踪、辅助决策），由 `frontend/`、`backend/` 与 `docs/` 三部分组成。
- AI 文档体系位于 [`docs/ai/`](docs/ai/README.md)，是项目的过程层：它不参与运行时，但记录了每一次 AI 介入的需求、命令、方案与结果。
- `docs/ai/` 与项目的关系：
  - 与 `docs/ARCHITECTURE.md` 对应：后者描述代码架构，前者记录架构是如何被 AI 一步步搭建和演进的。
  - 与 `README.md` 对应：根 `README.md` 提供项目入口，本文件与 `docs/ai/` 约束 AI 的所有后续操作。
  - 与代码对应：每条任务记录都写明涉及的文件路径与变更内容，可与 Git 提交互相印证。

## 2. 强制记录规范

每次 AI 操作必须完成以下三件事：

1. **新建任务记录**：在 `docs/ai/tasks/` 下按模板 `docs/ai/templates/task-record.md` 新建 `TASK-<三位编号>-<简述>.md`，编号递增、不复用。
2. **登记任务索引**：在 [`docs/ai/TASKS.md`](docs/ai/TASKS.md) 的表格中追加一行。
3. **登记所有命令**：AI 发出或执行的任何命令（终端、脚本、API 调用、Git 操作等）都写入 [`docs/ai/COMMANDS.md`](docs/ai/COMMANDS.md)，包含命令原文、目的与结果。

### 任务记录必须包含

- 基本信息：编号、日期、发起人、状态、关联提交
- 需求描述：用户原文或转述
- 背景与约束
- 解决方案：选型、思路、取舍理由
- 详细步骤：探索过程、试错与修正、生成或修改的文件（含路径）、关键代码片段说明
- 结果描述：实际产出、验证方式与结论
- 遗留问题 / 后续建议

### 其他规则

- 记录使用中文，客观准确，不得虚构未执行的操作。
- 历史记录只追加、不删除；确需更正时在原处标注 `（更正：...）`。
- 探索、调研、失败尝试、被否决的方案同样属于"详细步骤"，必须保留。
- 涉及密钥、令牌、个人隐私的内容不得写入文档。

## 3. 目录结构

```text
stock_concept_sys/
├─ AGENTS.md                  # AI 协作规范（本文件）
├─ README.md                  # 项目说明
├─ backend/README.md          # 后端使用说明（数据来源网页、数据库文件、脚本用法）
├─ docs/
│  ├─ ARCHITECTURE.md         # 前后端架构说明
│  └─ ai/
│     ├─ README.md            # AI 文档体系说明
│     ├─ TASKS.md             # AI 任务索引
│     ├─ COMMANDS.md          # AI 命令记录
│     ├─ tasks/               # 每条任务的完整记录
│     └─ templates/           # 记录模板
├─ backend/                   # FastAPI 后端
│  ├─ requirements.txt
│  ├─ .env.example
│  ├─ data/                   # 文件型数据库（CSV/JSON）：公共 data_sources.csv / stocks.csv；数据源子目录 ths/、tdx/、kaipanla/（内含 {source}_sectors.csv、{source}_concept_stocks.json、{source}_filters.json 等）
│  ├─ scripts/                # 数据源测试与抓取脚本
│  └─ app/ ...                # data_sources/sector/ 板块数据源，storage/ 文件库读写
└─ frontend/                  # Vite + React + TypeScript 前端
   ├─ package.json
   └─ src/ ...
```

## 4. 开发约定

- 后端：Python 3.11+ / FastAPI，分层为 `api -> services -> data_sources`，请求/响应模型放在 `schemas/`；新增行情数据源时实现 `data_sources/base.py` 中的 `MarketDataSource`。
- 前端：React + TypeScript + Vite，网络请求统一走 `src/api/`，状态与数据逻辑放在 `src/hooks/`，通用 UI 放在 `src/components/`，页面放在 `src/pages/`。
- 前后端通过 `/api/v1` 通信，开发环境由 Vite 代理到 `http://localhost:8000`。
- 不提交 `.env`、依赖目录与构建产物（见 `.gitignore`）。
- 本项目仅为研究辅助工具，不接入真实交易下单，界面与文档中不得出现诱导性投资建议。
