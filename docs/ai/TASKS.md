# AI 任务索引

> 每次 AI 操作都必须在此追加一行，并对应 `tasks/` 下的完整记录。编号递增、不复用。

| 编号 | 日期 | 任务 | 状态 | 详细记录 |
| --- | --- | --- | --- | --- |
| TASK-000 | 2026-12-16 | 初始化 Git 仓库并绑定远程 | 已完成 | [TASK-000](tasks/TASK-000-git-init.md) |
| TASK-001 | 2026-12-16 | 项目初始化与前后端架构搭建 | 已完成 | [TASK-001](tasks/TASK-001-project-scaffold.md) |
| TASK-002 | 2026-12-16 | 三类数据库文件与板块数据源获取（同花顺实现、通达信/开盘啦预留） | 已完成 | [TASK-002](tasks/TASK-002-sector-data-sources.md) |
| TASK-003 | 2026-12-16 | 将文件型数据库由 JSON 简化为 CSV | 已完成 | [TASK-003](tasks/TASK-003-csv-storage.md) |
| TASK-004 | 2026-12-16 | 同花顺板块爬虫：来源网页 https://q.10jqka.com.cn/gn/，完整获取 390 个概念板块 | 已完成（已被 TASK-005 修正取代） | [TASK-004](tasks/TASK-004-ths-concept-crawler.md) |
| TASK-005 | 2026-12-16 | 修正同花顺爬虫：只抓取首页字母/数字分组的全部概念板块列表（351 个） | 已完成 | [TASK-005](tasks/TASK-005-ths-concept-category-list.md) |
| TASK-006 | 2026-12-16 | 抓取同花顺全部概念下全部股票（仅代码+名称），保存为单个 JSON 文件（351 个概念 / 64753 条关系） | 已完成 | [TASK-006](tasks/TASK-006-ths-concept-stocks.md) |
| TASK-007 | 2026-12-17 | 补充记录同花顺全部概念获取与概念成分股获取的方法和细节 | 已完成 | [TASK-007](tasks/TASK-007-document-ths-methods.md) |
| TASK-008 | 2026-12-17 | 拉取仓库、完整阅读项目并准备开始后续任务 | 已完成 | [TASK-008](tasks/TASK-008-read-project-and-prepare.md) |
| TASK-009 | 2026-12-17 | 实现通达信概念板块数据源与全 A 股所属概念映射（概念集合文件 + 映射文件） | 已完成 | [TASK-009](tasks/TASK-009-tdx-concept-sectors.md) |
| TASK-010 | 2026-12-17 | 数据文件按数据源拆分并标注数据源名称（sectors_ths.csv / sectors_tdx.csv、ths_concept_stocks.json） | 已完成（命名已被 TASK-011 调整） | [TASK-010](tasks/TASK-010-split-data-files-by-source.md) |
| TASK-011 | 2026-12-17 | 数据文件改为以数据源名称开头命名（ths_sectors.csv / tdx_sectors.csv / kaipanla_sectors.csv） | 已完成 | [TASK-011](tasks/TASK-011-source-first-file-naming.md) |
| TASK-012 | 2026-12-17 | 在后台文档中补充通达信数据获取完整流程（数据来源、连接协议、概念与股票代码获取、名称关联） | 已完成 | [TASK-012](tasks/TASK-012-document-tdx-data-methods.md) |
