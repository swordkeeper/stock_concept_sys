# TASK-010：数据文件按数据源拆分并标注数据源名称

## 基本信息

| 字段 | 内容 |
| --- | --- |
| 编号 | TASK-010 |
| 日期 | 2026-12-17 |
| 发起人 | 用户 |
| 状态 | 已完成 |
| 关联提交 | 无（未授权提交，改动保留在工作区） |

## 需求描述

> 你做一个小的东西，就是首先呢就是你的这个数据啊，你分开它。并且把那个数据存数据的那个文件的名字呢，标注成，标注出通达信或者是同花顺。以及将来会要做到的开盘啦。你不要放在一起嘛。

## 背景与约束

- 背景：此前 `backend/data/sectors.csv` 把同花顺（351 条）与通达信（269 条）板块数据混在同一个 CSV 中，仅靠 `source` 列区分；同花顺成分股映射文件名为 `concept_stocks.json`，未标注数据源。
- 约束：按数据源分文件、文件名带数据源标识（同花顺 / 通达信，将来开盘啦）；保持 `FileStore` 读写接口和现有脚本调用方式尽量兼容；不提交/推送；按 `AGENTS.md` 留档。

## 解决方案

- 选型：板块数据按数据源分文件保存，命名规则 `sectors_{source_id}.csv`：
  - 同花顺：`backend/data/sectors_ths.csv`
  - 通达信：`backend/data/sectors_tdx.csv`
  - 开盘啦（预留）：`backend/data/sectors_kaipanla.csv`（实现后由同一规则自动生成）
- 映射文件同样带数据源前缀：`ths_concept_stocks.json`（原 `concept_stocks.json` 重命名）、`tdx_concept_stocks.json`。
- `data_sources.csv` 保留为各数据源的公共登记表；`stocks.csv` 保留为个股信息表。
- 思路：`FileStore` 增加 `sector_file(source_id)` 生成路径；`load_sectors(source_id)` 读指定源文件、`load_sectors()` 汇总全部 `sectors_*.csv`；`save_sector_items()` 覆盖写入该源专属文件（不再从混合文件中过滤旧行）。
- 取舍与备选方案：未给每个数据源再建子目录，直接以文件名后缀标识，简单直观且与原有 `backend/data/` 平铺结构一致。

## 详细步骤

1. 探索过程：
   - 用 Grep 搜索 `sectors.csv`、`sectors_file`、`concept_stocks.json` 的全部引用，定位 `file_store.py`、`fetch_ths_sectors.py`、`fetch_tdx_sectors.py`、`test_sector_sources.py`、`fetch_ths_concept_stocks.py`、README、ARCHITECTURE、AGENTS 等位置。
2. 数据文件拆分：
   - 读取原 `backend/data/sectors.csv`（620 行数据）按 `source` 分组写出：`sectors_ths.csv` 351 条、`sectors_tdx.csv` 269 条（均为 UTF-8 带 BOM、保持原列结构），删除 `sectors.csv`；
   - 将 `backend/data/concept_stocks.json` 重命名为 `backend/data/ths_concept_stocks.json`。
3. 修改文件：
   - `backend/app/storage/file_store.py`：新增 `SECTOR_FILE_TEMPLATE = "sectors_{source_id}.csv"` 与 `sector_file(source_id)`；移除 `self.sectors_file`；`load_sectors()` 汇总读取 `sectors_*.csv`；`save_sector_items()` 写入 `sector_file(source_id)`。
   - `backend/scripts/fetch_ths_sectors.py`、`fetch_tdx_sectors.py`、`test_sector_sources.py`：保存提示改用 `store.sector_file(source.source_id)`。
   - `backend/scripts/fetch_ths_concept_stocks.py`：`OUTPUT_FILE` 改为 `data/ths_concept_stocks.json`，更新注释中的 `sectors_ths.csv` / `ths_concept_stocks.json`。
   - `README.md`、`backend/README.md`、`docs/ARCHITECTURE.md`、`AGENTS.md`：同步新文件命名、目录结构、命令示例与命名规则说明。
4. 关键实现说明：
   - 每个 `sectors_{source_id}.csv` 内部仍保留 `source` 列，表头与原 `sectors.csv` 完全一致；
   - 未来新增数据源只需调用 `FileStore.save_sector_items(source_id, ...)`，自动写入对应 `sectors_{source_id}.csv`。

## 结果描述

- 实际产出：
  - `backend/data/sectors_ths.csv`（351 条，同花顺）
  - `backend/data/sectors_tdx.csv`（269 条，通达信）
  - `backend/data/ths_concept_stocks.json`（由 `concept_stocks.json` 重命名）
  - `backend/data/tdx_concept_stocks.json`（保持不变）
  - 原 `backend/data/sectors.csv` 已删除
- 验证方式与结论：
  - 校验脚本：`load_sectors()` 汇总 620 条，`load_sectors("ths")` 351 条（source 均为 ths），`load_sectors("tdx")` 269 条（source 均为 tdx）；`fetch_ths_concept_stocks.load_concepts()` 正常读取 351 个同花顺概念；
  - 临时目录测试：分别保存 ths/tdx 后生成 `sectors_ths.csv` 与 `sectors_tdx.csv` 两个独立文件，读取互不混合；
  - 重新运行 `scripts/fetch_tdx_sectors.py`：成功保存 269 条到 `backend/data/sectors_tdx.csv` 并更新 `data_sources.csv`；
  - `compileall` 与 `from app.main import app` 导入通过；代码与文档中无残留旧路径引用。

## 遗留问题 / 后续建议

- 本次改动尚未提交，待用户授权后执行 `git add` / `git commit` / `git push`。
- 历史任务记录（TASK-003 ~ TASK-009 及 COMMANDS 历史条目）中出现的旧文件名 `sectors.csv`、`concept_stocks.json` 为当时真实情况，按规则保留不改；当前实际文件名以本记录与最新文档为准。
- 开盘啦数据源实现时，按同一规则保存到 `sectors_kaipanla.csv`，映射文件建议命名为 `kaipanla_concept_stocks.json`。
