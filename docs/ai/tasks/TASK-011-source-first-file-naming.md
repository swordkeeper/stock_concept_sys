# TASK-011：数据文件改为以数据源名称开头命名

## 基本信息

| 字段 | 内容 |
| --- | --- |
| 编号 | TASK-011 |
| 日期 | 2026-12-17 |
| 发起人 | 用户 |
| 状态 | 已完成 |
| 关联提交 | 无（未授权提交，改动保留在工作区） |

## 需求描述

> 还有你这个命名，你这个命名，你都要以通达信或者同花顺或者开盘啦为开头。你这个 sectors 为什么是 .csv 后缀？先以通达信或者同花顺或者开盘啦为开头，来区分。

## 背景与约束

- 背景：TASK-010 已将板块数据按数据源拆分，但文件名为 `sectors_ths.csv`、`sectors_tdx.csv`，以 `sectors` 开头而不是数据源开头。
- 约束：所有按数据源保存的数据文件统一以数据源标识开头（`ths` / `tdx` / `kaipanla`）；公共登记文件 `data_sources.csv`、`stocks.csv` 不是单数据源文件，保持不变；不提交/推送；按 `AGENTS.md` 留档。

## 解决方案

- 选型：命名规则改为 `{source_id}_sectors.csv`：
  - 同花顺：`backend/data/ths_sectors.csv`
  - 通达信：`backend/data/tdx_sectors.csv`
  - 开盘啦（预留）：`backend/data/kaipanla_sectors.csv`
- 映射文件原本已符合要求：`ths_concept_stocks.json`、`tdx_concept_stocks.json`，保持不变。
- 思路：修改 `FileStore` 的 `SECTOR_FILE_TEMPLATE` 为 `"{source_id}_sectors.csv"`，汇总读取 glob 改为 `*_sectors.csv`；重命名现有两个数据文件；同步脚本与文档中的全部路径引用。

## 详细步骤

1. 重命名数据文件：
   - `backend/data/sectors_ths.csv` → `backend/data/ths_sectors.csv`（351 条）
   - `backend/data/sectors_tdx.csv` → `backend/data/tdx_sectors.csv`（269 条）
2. 修改代码：
   - `backend/app/storage/file_store.py`：`SECTOR_FILE_TEMPLATE = "{source_id}_sectors.csv"`；`load_sectors()` 汇总 glob 由 `sectors_*.csv` 改为 `*_sectors.csv`；更新注释与 docstring。
   - `backend/scripts/fetch_ths_concept_stocks.py`：注释中的概念清单路径改为 `backend/data/ths_sectors.csv`。
3. 修改文档：
   - `README.md`、`backend/README.md`、`docs/ARCHITECTURE.md`、`AGENTS.md`：全部旧文件名替换为 `ths_sectors.csv`、`tdx_sectors.csv`、`kaipanla_sectors.csv`，命名规则改为 `{source_id}_sectors.csv`。
4. 试错与修正：
   - 首次改名后校验发现 `load_sectors()` 汇总结果为 0 条，原因是 glob 仍为 `sectors_*.csv`；改为 `*_sectors.csv` 后恢复 620 条。

## 结果描述

- 实际产出：
  - `backend/data/ths_sectors.csv`（351 条，同花顺）
  - `backend/data/tdx_sectors.csv`（269 条，通达信）
  - `backend/data/ths_concept_stocks.json`、`backend/data/tdx_concept_stocks.json`（名称已以数据源开头）
- 验证方式与结论：
  - `FileStore.sector_file("ths")` → `ths_sectors.csv`、`sector_file("tdx")` → `tdx_sectors.csv`、`sector_file("kaipanla")` → `kaipanla_sectors.csv`；
  - `load_sectors()` 汇总 620 条，`load_sectors("ths")` 351 条，`load_sectors("tdx")` 269 条；
  - 重新运行 `scripts/fetch_tdx_sectors.py` 成功保存到 `backend/data/tdx_sectors.csv`（269 条）；
  - `compileall` 与 `from app.main import app` 导入通过；代码与文档中无旧命名残留。

## 遗留问题 / 后续建议

- 本次改动尚未提交，待用户授权后执行 `git add` / `git commit` / `git push`。
- 历史任务记录 TASK-010 中出现的 `sectors_ths.csv` / `sectors_tdx.csv` 为当时命名，按规则保留；当前实际文件名以本记录与最新文档为准。
