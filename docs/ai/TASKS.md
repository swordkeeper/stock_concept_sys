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
| TASK-013 | 2026-12-17 | 实现开盘啦/开盘红概念板块数据源（概念列表 + 全 A 股所属概念映射） | 已完成 | [TASK-013](tasks/TASK-013-kaipanla-concept-sectors.md) |
| TASK-014 | 2026-12-17 | 开盘啦数据第一遍清洗：删除 32 个地域类概念并另存被删内容（概念 + 映射两个文件） | 已完成 | [TASK-014](tasks/TASK-014-clean-kaipanla-region-concepts.md) |
| TASK-015 | 2026-12-17 | 三数据源通用概念筛选规则文件（ths/tdx/kaipanla_filters.json）与清洗程序 `apply_concept_filters.py` | 已完成 | [TASK-015](tasks/TASK-015-generic-concept-filter-rules.md) |
| TASK-016 | 2026-12-17 | 编写概念筛选（Filter）功能完整文档 `docs/CONCEPT_FILTER.md` 并补充程序 docstring | 已完成 | [TASK-016](tasks/TASK-016-document-concept-filter.md) |
| TASK-017 | 2026-12-17 | `backend/data` 按数据源拆分子目录 `ths/`、`tdx/`、`kaipanla/` 并适配代码与文档路径 | 已完成 | [TASK-017](tasks/TASK-017-data-subfolders-by-source.md) |
| TASK-018 | 2026-12-17 | 通达信筛选规则新增 4 条（删除 通达信88、含H股、含B股、含GDR）并执行清洗 | 已完成 | [TASK-018](tasks/TASK-018-tdx-filter-special-concepts.md) |
| TASK-019 | 2026-12-17 | 同花顺筛选规则新增 3 条（删除 同花顺出海50、同花顺漂亮100、同花顺中特估100）并执行清洗 | 已完成 | [TASK-019](tasks/TASK-019-ths-filter-special-concepts.md) |
| TASK-020 | 2026-12-17 | 三列概念对照页面（同花顺 / 通达信 / 开盘啦筛选后概念，扁平气泡 + 前导数字占位，无连线） | 已完成 | [TASK-020](tasks/TASK-020-concept-board-page.md) |
| TASK-021 | 2026-12-17 | 概念气泡手动拖动排序（列内拖动、无上下箭头） | 已完成 | [TASK-021](tasks/TASK-021-drag-reorder-concept-pills.md) |
| TASK-022 | 2026-12-17 | 手动点击跨列连线（SVG 三次贝塞尔曲线，支持多条与拖动跟随） | 已完成 | [TASK-022](tasks/TASK-022-manual-curved-links.md) |
| TASK-023 | 2026-12-17 | 线段悬停显示 × 标记并支持双击删除连线 | 已完成 | [TASK-023](tasks/TASK-023-delete-link-on-double-click.md) |
| TASK-024 | 2026-12-17 | 编写概念关联网页专题文档并同步架构/前后端说明，提交推送（制作概念关联网页） | 已完成 | [TASK-024](tasks/TASK-024-document-concept-board-and-commit.md) |
