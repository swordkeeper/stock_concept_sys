# TASK-003：将文件型数据库由 JSON 简化为 CSV

## 基本信息

| 字段 | 内容 |
| --- | --- |
| 编号 | TASK-003 |
| 日期 | 2026-12-16 |
| 发起人 | 用户 |
| 状态 | 已完成 |
| 关联提交 | 见 `git log`（提交说明：`refactor: simplify file database to plain CSV files`） |

## 需求描述

> 你不用写得那么复杂，数据库很简单，就是几个文件。铭文的文件就可以了，甚至是 CSV。

## 背景与约束

- 背景：TASK-002 将三类数据文件实现为 JSON，用户认为过于复杂，希望数据库就是几个简单的明文文件，CSV 即可。
- 约束：保持 `FileStore` 的调用接口不变，尽量不影响脚本与文档结构；记录本次变更。

## 解决方案

- 三个数据文件由 JSON 改为 CSV（UTF-8 带 BOM，Excel 可直接打开）：
  - `backend/data/data_sources.csv`：`id,name,category,position,status,source_url,description,last_fetched_at,last_count,last_error`
  - `backend/data/stocks.csv`：`symbol,name,market,source,updated_at`
  - `backend/data/sectors.csv`：`source,source_name,category,code,name,change_percent,total_volume,total_amount,net_inflow,up_count,down_count,avg_price,constituent_count,lead_stock_name,lead_stock_symbol,lead_stock_price,lead_stock_change_percent,extras,fetched_at`
- `app/storage/file_store.py` 重写为基于标准库 `csv` 的读写；删除 JSON 文件；`save_sector_items` 简化为直接返回保存条数，去掉多余的 `meta`/`counts_by_category` 参数。
- 保留 `extra` 字段以 JSON 字符串写入 `extras` 列（涉及的概念补充信息）。

## 详细步骤

1. 删除 `backend/data/data_sources.json`、`stocks.json`、`sectors.json`。
2. 新建三个 CSV 文件（`data_sources.csv` 预置 ths/tdx/kaipanla 三行，其余仅表头）。
3. 重写 `app/storage/file_store.py` 为 CSV 实现（`_read_rows` / `_write_rows` / `load_*` / `update_data_source` / `save_sector_items`），保持原子写入。
4. 调整 `scripts/fetch_ths_sectors.py` 与 `scripts/test_sector_sources.py`：去掉 `meta` 传参，保存结果直接使用返回条数。
5. 实测：`scripts/test_sector_sources.py` 同花顺成功 388 条（concept=298、industry=90）；`scripts/fetch_ths_sectors.py` 成功保存 388 条到 `data/sectors.csv` 并更新 `data/data_sources.csv`。
6. 校验 CSV：`sectors.csv` 共 389 行（含表头）、53813 字节；`data_sources.csv` 4 行，ths 行 `last_count=388`、`last_fetched_at=2026-12-16T22:40:45+08:00`。
7. 更新 `README.md`、`docs/ARCHITECTURE.md`、`AGENTS.md` 中的文件说明，在 TASK-002 添加更正标注，登记 TASK-003 与命令。

## 结果描述

- 数据库即为 `backend/data/` 下三个可直接查看/编辑的 CSV 明文文件。
- 同花顺测试与抓取保存脚本在 CSV 存储下均运行成功。
- 改动已提交本地 `main`（`473afd1`）；推送因本机无法连接 github.com:443 失败，网络恢复后执行 `git push` 即可。

## 遗留问题 / 后续建议

- 若要继续简化，可将板块数据改为"每个数据源一个 CSV"；当前单文件按 `source` 列区分。
- 通达信、开盘啦/开盘红数据源与个股数据仍需实现。
