# TASK-015：三数据源通用概念筛选规则文件与清洗程序

## 基本信息

| 字段 | 内容 |
| --- | --- |
| 编号 | TASK-015 |
| 日期 | 2026-12-17 |
| 发起人 | 用户 |
| 状态 | 已完成 |
| 关联提交 | 无（未授权提交，改动保留在工作区） |

## 需求描述

> 嗯，你在这个后台呢？写写三份文件。那这个三份文件呢，分别是对应的是同花顺的、通达信的，还有这个开盘啦的。……这个数据是有用户规定的。就比如说我刚才说的那句话。删除开盘了所有跟地域相关的板块。这就是一个筛选条件。我让你写的这三份筛选文件呢，里边呢？现在目前，一初始化是空的。然后呢，用户可以从中添加筛选条件，就比如说我刚才那个删除地域名，这一条就应该放在这个文件里边。然后呢以后其他的板块也是，如果哪个板块里边添加了什么筛选条件？……程序运行的时候呢，就会提取到这个筛选条件，然后再筛，执行……将同花顺的这个概念删除，包括它的对应的股票。也删除。删除了之后呢，和这个开盘了类似一样的。它不是真正的删除，它只是把它移放到另外一个文件里边，并从原先的那个文件里边剔除出去。

## 背景与约束

- 背景：TASK-014 使用专用脚本 `clean_kaipanla_regions.py` 清洗了开盘啦地域概念；需求改为三数据源统一的规则文件驱动机制。
- 目标：新增 `ths_filters.json`、`tdx_filters.json`、`kaipanla_filters.json` 三份用户可编辑规则文件（同花顺/通达信初始 `rules` 为空，开盘啦迁入 `region` 规则）；新增通用筛选程序读取规则并清洗对应数据文件，被删内容另存 `*_removed` 文件。
- 约束：不提交/推送；不新增第三方依赖；规则文件以数据源名开头（延续命名约定）；清洗为“移出”而非真正删除。

## 解决方案

- 三份规则文件（`backend/data/`）：
  - `ths_filters.json`、`tdx_filters.json`：`rules: []` 初始为空；
  - `kaipanla_filters.json`：内置 `region` 规则（32 个地域概念代码 + 名称）。
- 规则格式：每条规则含 `id`、`enabled`、`description`、`match`；`match` 支持 `codes`（代码精确）、`names`（名称精确）、`name_contains`（名称包含关键词）、`name_regex`（正则 `re.search`）；同一条规则内及多条规则之间均为 OR 匹配。
- 通用逻辑 `backend/app/services/concept_filter.py`：
  - 读取 `{source}_filters.json`；无启用规则或无命中时不修改任何文件；
  - 从 `{source}_sectors.csv` 删除命中概念行；
  - 从 `{source}_concept_stocks.json` 的 `concepts` 删除命中概念；若有反向 `stocks`，从每只股票 `concepts` 中移除并重算 `concept_count`；
  - 重算 `concept_count`、`total_stock_links`、`stock_with_concept_count`、`stock_without_concept_count`（以及同花顺的 `finished/complete/incomplete_concept_count`），写入 `filtering` 统计；
  - 被删内容合并到 `{source}_sectors_removed.csv` 与 `{source}_concept_stocks_removed.json`（多次运行累计，不覆盖历史被删概念）；
  - 更新 `data/data_sources.csv` 中对应数据源 `last_count`。
- 命令行程序 `backend/scripts/apply_concept_filters.py`：支持 `--source {all,ths,tdx,kaipanla}`、`--dry-run`。
- 旧专用脚本 `scripts/clean_kaipanla_regions.py` 已删除，由通用程序替代；开盘啦的 `region` 规则迁入 `kaipanla_filters.json`。

## 详细步骤

1. 检查三数据源文件结构、概念名称唯一性及 `FileStore` 接口。
2. 创建 `ths_filters.json`、`tdx_filters.json`（空规则）与 `kaipanla_filters.json`（迁入 `region` 规则）。
3. 实现 `app/services/concept_filter.py` 与 `scripts/apply_concept_filters.py`。
4. 将开盘啦当前清洗后主文件与 `*_removed` 文件合并恢复为原始 717 概念数据，再运行通用脚本 `apply_concept_filters.py --source all` 验证：
   - 同花顺/通达信因规则为空被跳过；
   - 开盘啦按 `region` 规则删除 32 个概念、5969 条关系、4171 只受影响股票，主文件剩 685 个概念、84558 条关系，与 TASK-014 结果完全一致（被删概念代码/名称/关系数/影响股票数逐项比对一致）。
5. 在系统临时目录复制同花顺/通达信数据并写入测试规则，验证通用逻辑对无反向 `stocks`（同花顺）与有反向 `stocks`（通达信）均能正确清洗、生成被删文件并重算统计。
6. 删除旧脚本，更新 `backend/README.md`、`README.md`、`docs/ARCHITECTURE.md`，登记 TASK-015 与命令台账。

## 结果描述

- 新增文件：
  - `backend/data/ths_filters.json`、`backend/data/tdx_filters.json`（初始 `rules` 为空）；
  - `backend/data/kaipanla_filters.json`（内置 `region` 规则）；
  - `backend/app/services/concept_filter.py`；
  - `backend/scripts/apply_concept_filters.py`。
- 开盘啦数据维持清洗后结果：主文件 685 个概念 / 84558 条关系；`*_removed` 文件 32 个概念 / 5969 条关系 / 4171 只受影响股票；`data_sources.csv` 中 `kaipanla.last_count=685`。
- 验证：临时目录测试同花顺（删除 `阿尔茨海默概念`，46 条关系）与通达信（删除 `通达信88`，88 条关系）均正确更新主文件、反向股票概念、被删文件与统计；再次运行 `apply_concept_filters.py --source all --dry-run` 幂等无改动。

## 遗留问题 / 后续建议

- 被删内容累计保存在 `*_removed` 文件中，主文件不会自动恢复；如需重建，重新运行对应 `fetch_*` 脚本生成原始数据后再运行 `apply_concept_filters.py`。
- 本次改动尚未提交，待用户授权后执行 `git add` / `git commit` / `git push`。
