# AI 文档体系说明

本目录是 `stock_concept_sys` 项目的 **AI 操作记录层**，由根目录 [`AGENTS.md`](../../AGENTS.md) 强制约束。

## 与项目的关联

```text
用户需求
   │
   ▼
AI 操作 ──► 读取 AGENTS.md / docs/ai/TASKS.md
   │
   ├─► 修改 frontend/ 或 backend/（运行时层）
   │
   └─► 写入 docs/ai/（过程层）
         ├─ TASKS.md        任务索引
         ├─ COMMANDS.md     命令台账
         └─ tasks/          每条任务的完整记录
```

- **运行时层**：`frontend/`（界面）与 `backend/`（接口、服务、数据源），架构见 [`../ARCHITECTURE.md`](../ARCHITECTURE.md)。
- **过程层**：本目录。它不参与构建和运行，但保证项目中每一次 AI 介入都有迹可循，与 Git 提交、代码文件互相印证。
- **入口关联**：根 `README.md` 的项目导航指向本目录；根 `AGENTS.md` 规定记录义务；两者共同把 AI 文档体系挂接到项目生命周期上。

## 文件清单

| 文件 | 作用 |
| --- | --- |
| [`TASKS.md`](TASKS.md) | 全部 AI 任务的索引表，按时间与编号排列 |
| [`COMMANDS.md`](COMMANDS.md) | 全部 AI 命令/指令台账（含目的与结果） |
| [`tasks/`](tasks/) | 每条任务的完整记录：需求、背景、方案、详细步骤、结果 |
| [`templates/task-record.md`](templates/task-record.md) | 新建任务记录的模板 |

## 记录流程

1. **开始前**：阅读 `AGENTS.md` 与 `TASKS.md`，确认编号顺延，避免重复。
2. **执行中**：每条发出的命令同步登记到 `COMMANDS.md`。
3. **结束后**：从模板复制生成 `tasks/TASK-XXX-*.md`，补全内容并在 `TASKS.md` 追加索引。

## 编号规则

- 任务：`TASK-000`、`TASK-001`……三位递增，永不复用。
- 命令：`CMD-0001`、`CMD-0002`……四位递增，永不复用。
- 日期统一使用 `YYYY-MM-DD`。

## 写作要求

- 真实：只记录实际执行过的操作及其真实结果。
- 完整：探索、失败尝试、被否决的方案也要写入"详细步骤"。
- 可追溯：写明涉及的文件路径、接口、关键代码位置及关联提交。
- 不泄露：不得记录密钥、令牌、账号密码等敏感信息。
