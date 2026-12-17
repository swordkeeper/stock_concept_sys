# TASK-016：编写概念筛选（Filter）功能完整文档

## 基本信息

| 字段 | 内容 |
| --- | --- |
| 编号 | TASK-016 |
| 日期 | 2026-12-17 |
| 发起人 | 用户 |
| 状态 | 已完成 |
| 关联提交 | 无（未授权提交，改动保留在工作区） |

## 需求描述

> 这些执行规则，写到这个程序的文档里，就是我刚才说的这个。这个 filter 功能，写到这个程序里，过以后我会具体实现这个功能，并往这个功能里添加具体的筛选条件。

## 背景与约束

- 背景：TASK-015 已实现三数据源通用筛选规则文件与 `apply_concept_filters.py`，但完整执行规则只分散在代码 docstring 与 `backend/README.md` 的章节中。
- 目标：为 filter 功能编写独立、完整的程序文档，说明规则文件格式、匹配语义、执行流程、输出文件变化、添加筛选条件方法、注意事项与后续扩展位置，便于用户后续自行添加具体筛选条件。
- 约束：不改变运行时代码逻辑与数据文件；不提交/推送；按 `AGENTS.md` 留档。

## 解决方案

- 新增 `docs/CONCEPT_FILTER.md`，共 10 节：
  1. 功能概述；
  2. 相关文件清单；
  3. 规则文件结构（顶层字段、单条规则字段、`match` 支持的 `codes`/`names`/`name_contains`/`name_regex`）；
  4. 匹配语义（OR 规则、空 match 报错、正则校验、代码集合一致性校验）；
  5. 执行流程（读取规则 → 加载校验 → 匹配 → dry-run → 合并被删文件 → 更新主映射 → 原子写入 → 更新 `data_sources.csv`）；
  6. 文件变化详解（主 CSV、主 JSON、被删 CSV、被删 JSON 及 `filtering` 字段）；
  7. 如何添加筛选条件（示例、启用/停用、`--dry-run`、典型工作流）；
  8. 当前内置规则与结果（THS/TDX 为空，KPL 内置 `region` 规则及结果）；
  9. 注意事项（不自动恢复、合并累计、股票条目保留、校验失败即停等）；
  10. 后续扩展位置（`_compile_rule`、`concept_matches`、`apply_filters_to_source` 动作扩展与文档同步）。
- 扩充 `backend/scripts/apply_concept_filters.py` 模块 docstring：写入完整规则文件结构、6 条执行规则、用法，并注明完整文档路径 `docs/CONCEPT_FILTER.md`。
- 在 `backend/README.md`、根 `README.md`、`docs/ARCHITECTURE.md` 增加指向 `docs/CONCEPT_FILTER.md` 的链接。

## 详细步骤

1. 查看 `docs/` 目录与 `AGENTS.md` 中关于文档位置的约定。
2. 编写 `docs/CONCEPT_FILTER.md`。
3. 扩充 `apply_concept_filters.py` 文档字符串，并在三处项目文档添加链接。
4. 运行 `apply_concept_filters.py --source all --dry-run` 确认程序未受影响。
5. 登记 TASK-016 与命令台账。

## 结果描述

- 实际产出：`docs/CONCEPT_FILTER.md`（280 行完整 filter 功能文档）、`apply_concept_filters.py` 完整规则 docstring、三处文档链接。
- 验证方式与结论：`python scripts/apply_concept_filters.py --source all --dry-run` 正常输出：ths/tdx 无规则跳过，kaipanla 有 1 条规则但当前数据无匹配；运行时代码与数据文件未改动。

## 遗留问题 / 后续建议

- 后续新增筛选字段或动作时，按 `docs/CONCEPT_FILTER.md` 第 10 节位置扩展并同步更新文档。
- 本次改动尚未提交，待用户授权后执行 `git add` / `git commit` / `git push`。
