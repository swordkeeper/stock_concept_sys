# TASK-018：通达信筛选规则新增 4 个待删除概念并执行

## 基本信息

| 字段 | 内容 |
| --- | --- |
| 编号 | TASK-018 |
| 日期 | 2026-12-17 |
| 发起人 | 用户 |
| 状态 | 已完成 |
| 关联提交 | 无（未授权提交，改动保留在工作区） |

## 需求描述

> 好了，在这个通达信的这个 filter 里边，通达信的这个 filter 里边。删除好几个概念，首先删除的是通达信88。然后删除的是含 H 股。还有含有B股、含GDR。你就先加入这几个。

## 背景与约束

- 背景：TASK-017 已把数据按数据源拆分为子目录，通达信规则文件 `backend/data/tdx/tdx_filters.json` 初始 `rules` 为空；TASK-015 的通用筛选程序已就绪。
- 目标：在通达信规则文件中加入 4 条规则并执行，将 `通达信88`、`含H股`、`含B股`、`含GDR` 从通达信主文件移出到 `*_removed` 文件，同时清理股票反向关联。
- 约束：按通用筛选机制执行，不真正删除；不提交/推送；遵循 `AGENTS.md` 留档。

## 解决方案

- 在 `backend/data/tdx/tdx_filters.json` 的 `rules` 中新增 4 条独立规则（便于单独启用/停用）：
  - `remove-tdx88`：`match.names = ["通达信88"]`
  - `remove-h-share`：`match.names = ["含H股"]`
  - `remove-b-share`：`match.names = ["含B股"]`
  - `remove-gdr`：`match.names = ["含GDR"]`
- 执行 `scripts/apply_concept_filters.py --source tdx`，由通用逻辑完成：
  - 从 `data/tdx/tdx_sectors.csv` 删除 4 行；
  - 从 `data/tdx/tdx_concept_stocks.json` 的 `concepts` 删除 4 个概念，从每只股票 `concepts` 中移除对应概念并重算 `concept_count`；
  - 被移出内容写入 `data/tdx/tdx_sectors_removed.csv` 与 `data/tdx/tdx_concept_stocks_removed.json`；
  - 重算统计并更新 `data_sources.csv` 中 `tdx.last_count=265`。
- 文档同步：`backend/README.md`、`README.md`、`docs/ARCHITECTURE.md`、`docs/CONCEPT_FILTER.md` 更新通达信筛选规则与清洗后结果；`AGENTS.md` 目录说明同步为数据源子目录结构。

## 详细步骤

1. 核对通达信数据中四个概念的确切名称与规模：`通达信88`（88 只）、`含H股`（211 只）、`含B股`（71 只）、`含GDR`（23 只），合计 393 条关系。
2. 编辑 `data/tdx/tdx_filters.json` 加入 4 条规则。
3. 先 `--dry-run` 确认命中 4 个概念、393 条关系，再正式执行 `--source tdx`。
4. 校验主文件与被删文件的概念数、关系数、反向股票 `concept_count`、`data_sources.csv` 的 `last_count`。
5. 更新文档并登记 TASK-018 与命令台账。

## 结果描述

- 通达信主文件：
  - `data/tdx/tdx_sectors.csv`：265 条（原 269）；
  - `data/tdx/tdx_concept_stocks.json`：概念 265 个、关系 41054 条、全 A 股 5587 只（有概念 5380 只、无概念 207 只），`filtering.rules` 记录 4 条规则；
  - `data/data_sources.csv`：`tdx.last_count=265`。
- 被删文件：
  - `data/tdx/tdx_sectors_removed.csv`：4 条概念行；
  - `data/tdx/tdx_concept_stocks_removed.json`：4 个概念（含成分股）、366 只受影响股票、393 条关系。
- 验证：主文件概念侧/股票侧关系数一致（41054 = 41054）；被删文件概念侧/股票侧一致（393 = 393）；主文件股票 `concepts` 中无四个被删概念残留；再次 `--dry-run` 显示无匹配。

## 遗留问题 / 后续建议

- 后续可在 `tdx_filters.json` 继续追加筛选规则并运行 `apply_concept_filters.py --source tdx`；被删内容会合并累计到 `*_removed` 文件。
- 本次改动尚未提交，待用户授权后执行 `git add` / `git commit` / `git push`。
