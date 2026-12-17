# TASK-019：同花顺筛选规则新增 3 个待删除概念并执行

## 基本信息

| 字段 | 内容 |
| --- | --- |
| 编号 | TASK-019 |
| 日期 | 2026-12-17 |
| 发起人 | 用户 |
| 状态 | 已完成 |
| 关联提交 | `58073ca` 概念的第一遍筛选 filter（已推送 `origin/main`） |

## 需求描述

> 同理，删除同花顺的一些一些概念。比如说同花顺出海 50、同花顺漂亮 100、同花顺中特估 100。

## 背景与约束

- 背景：`backend/data/ths/ths_filters.json` 初始 `rules` 为空，通用筛选程序已就绪；同花顺映射文件没有反向 `stocks`，只有 `concepts`。
- 目标：在同花顺规则文件中加入 3 条规则并执行，将 `同花顺出海50`、`同花顺漂亮100`、`同花顺中特估100` 从主文件移出到 `*_removed` 文件。
- 约束：按通用筛选机制执行，不真正删除；不提交/推送；遵循 `AGENTS.md` 留档。

## 解决方案

- 在 `backend/data/ths/ths_filters.json` 的 `rules` 中新增 3 条独立规则：
  - `remove-ths-overseas50`：`match.names = ["同花顺出海50"]`
  - `remove-ths-beautiful100`：`match.names = ["同花顺漂亮100"]`
  - `remove-ths-zhongtegu100`：`match.names = ["同花顺中特估100"]`
- 执行 `scripts/apply_concept_filters.py --source ths`：
  - 从 `data/ths/ths_sectors.csv` 删除 3 行；
  - 从 `data/ths/ths_concept_stocks.json` 的 `concepts` 删除 3 个概念，重算 `concept_count`、`total_stock_links`、`finished/complete/incomplete_concept_count`；
  - 被移出内容写入 `data/ths/ths_sectors_removed.csv` 与 `data/ths/ths_concept_stocks_removed.json`（按被删概念重建受影响股票视图）；
  - 更新 `data_sources.csv` 中 `ths.last_count=348`。
- 文档同步：`backend/README.md`、`README.md`、`docs/ARCHITECTURE.md`、`docs/CONCEPT_FILTER.md`。

## 详细步骤

1. 核对同花顺数据中三个概念的确切名称与规模：`同花顺出海50`（50 只）、`同花顺漂亮100`（100 只）、`同花顺中特估100`（100 只），合计 250 条关系。
2. 编辑 `data/ths/ths_filters.json` 加入 3 条规则。
3. 先 `--dry-run` 确认命中 3 个概念、250 条关系，再正式执行 `--source ths`。
4. 校验主文件与被删文件的概念数、关系数、`data_sources.csv` 的 `last_count`。
5. 更新文档并登记 TASK-019 与命令台账。

## 结果描述

- 同花顺主文件：
  - `data/ths/ths_sectors.csv`：348 条（原 351）；
  - `data/ths/ths_concept_stocks.json`：概念 348 个、关系 64503 条，`complete_concept_count=348`、`incomplete_concept_count=0`，`filtering.rules` 记录 3 条规则；
  - `data/data_sources.csv`：`ths.last_count=348`。
- 被删文件：
  - `data/ths/ths_sectors_removed.csv`：3 条概念行；
  - `data/ths/ths_concept_stocks_removed.json`：3 个概念（含成分股）、213 只受影响股票、250 条关系。
- 验证：主文件概念侧关系数一致（64503 = 64503）；被删文件概念侧/股票侧一致（250 = 250）；`FileStore.load_sectors("ths")` 返回 348 条，全量汇总 1298 条（348+265+685）；再次 `--dry-run` 显示三个数据源均无新增命中。

## 遗留问题 / 后续建议

- 后续可在 `ths_filters.json` 继续追加筛选规则并运行 `apply_concept_filters.py --source ths`；被删内容会合并累计到 `*_removed` 文件。
- 本次改动尚未提交，待用户授权后执行 `git add` / `git commit` / `git push`。
