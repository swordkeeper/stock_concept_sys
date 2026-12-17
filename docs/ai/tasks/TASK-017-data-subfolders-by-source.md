# TASK-017：backend/data 按数据源拆分子目录

## 基本信息

| 字段 | 内容 |
| --- | --- |
| 编号 | TASK-017 |
| 日期 | 2026-12-17 |
| 发起人 | 用户 |
| 状态 | 已完成 |
| 关联提交 | 无（未授权提交，改动保留在工作区） |

## 需求描述

> 嗯，你这个 data 文件夹下，你最好分个子文件夹吧。然后呢分别对应着三个不同的。数据源。的文件。放到不同的文件夹里边，你现在好乱呀。

## 背景与约束

- 背景：`backend/data/` 根目录下同时平铺同花顺、通达信、开盘啦三个数据源的概念、映射、规则与被删文件，较为混乱。
- 目标：按数据源拆分子目录 `ths/`、`tdx/`、`kaipanla/`，公共文件 `data_sources.csv`、`stocks.csv` 保留在 `data/` 根目录；文件名继续保持以数据源开头。
- 约束：不改变数据内容与筛选逻辑；不提交/推送；遵循 `AGENTS.md` 留档。

## 解决方案

- 目录结构调整为：

```text
backend/data/
├─ data_sources.csv
├─ stocks.csv
├─ ths/
│  ├─ ths_sectors.csv
│  ├─ ths_concept_stocks.json
│  └─ ths_filters.json
├─ tdx/
│  ├─ tdx_sectors.csv
│  ├─ tdx_concept_stocks.json
│  └─ tdx_filters.json
└─ kaipanla/
   ├─ kaipanla_sectors.csv
   ├─ kaipanla_concept_stocks.json
   ├─ kaipanla_sectors_removed.csv
   ├─ kaipanla_concept_stocks_removed.json
   └─ kaipanla_filters.json
```

- 代码路径适配：
  - `app/storage/file_store.py`：`sector_file(source_id)` 改为 `data/{source_id}/{source_id}_sectors.csv`；`load_sectors()` 汇总读取改为 `glob("*/*_sectors.csv")`；`_write_rows()` 写入前自动创建父目录；
  - `app/services/concept_filter.py`：`filters_file` / `sectors_file` / `mapping_file` / `removed_sectors_file` / `removed_mapping_file` 全部改为 `data/{source_id}/...`；
  - `scripts/fetch_ths_concept_stocks.py`、`fetch_tdx_concept_stocks.py`、`fetch_kaipanla_concept_stocks.py`：`OUTPUT_FILE` 改为对应子目录；
  - `scripts/apply_concept_filters.py` 及相关 docstring 更新路径说明。
- 文档同步：`README.md`、`backend/README.md`（含目录树）、`docs/ARCHITECTURE.md`、`docs/CONCEPT_FILTER.md` 中当前数据文件路径统一更新为子目录形式；历史任务记录（TASK-009~016）保持当时事实不改写。

## 详细步骤

1. 查看 `backend/data/` 现状与代码/文档中的路径引用。
2. 创建 `ths/`、`tdx/`、`kaipanla/` 子目录并移动对应文件。
3. 修改 `FileStore`、`concept_filter`、三个抓取脚本与筛选脚本的路径逻辑。
4. 批量更新项目文档中的路径并手工调整 `README.md`、`backend/README.md` 目录树。
5. 运行校验：读取三数据源概念数、筛选路径、筛选程序 `--dry-run`。
6. 登记 TASK-017 与命令台账。

## 结果描述

- 目录迁移：`backend/data/` 根目录仅保留 `data_sources.csv`、`stocks.csv` 和 `ths/`、`tdx/`、`kaipanla/` 三个子目录。
- 验证结果：
  - `FileStore.load_sectors()`：ths 351、tdx 269、kaipanla 685，合计 1305，与迁移前一致；
  - `FileStore.sector_file()` 返回 `data/ths/ths_sectors.csv`、`data/tdx/tdx_sectors.csv`、`data/kaipanla/kaipanla_sectors.csv`；
  - `concept_filter` 五个路径函数均指向对应子目录且文件存在性符合预期（ths/tdx 无被删文件，kaipanla 有）；
  - `fetch_ths_concept_stocks.load_concepts(FileStore())` 读取 351 个概念正常；
  - `apply_concept_filters.py --source all --dry-run` 正常：ths/tdx 无规则跳过，kaipanla 1 条规则无匹配。

## 遗留问题 / 后续建议

- 后续如重新运行抓取脚本，输出会自动写入对应数据源子目录。
- 本次改动尚未提交，待用户授权后执行 `git add` / `git commit` / `git push`。
