# 概念筛选（Filter）功能说明

本文档说明同花顺 / 通达信 / 开盘啦三个数据源通用的概念筛选（filter）功能：规则文件格式、匹配语义、执行流程、输出文件变化、如何添加筛选条件以及后续扩展位置。本文档只描述机制，不改变现有数据；具体筛选条件由用户在规则文件中添加。

## 1. 功能概述

- 每个数据源对应一份用户可编辑的规则文件：`backend/data/{source}/{source}_filters.json`；
- 程序 `backend/scripts/apply_concept_filters.py` 读取规则文件，提取启用的筛选条件；
- 命中的概念会从主数据文件中**移出**（不是真正删除）：
  - 从 `{source}/{source}_sectors.csv` 删除对应概念行；
  - 从 `{source}/{source}_concept_stocks.json` 的 `concepts` 删除对应概念；
  - 若映射文件含反向 `stocks`，从每只股票的 `concepts` 中移除对应概念并重算 `concept_count`；
- 被移出的内容合并保存到两个专用文件：
  - `{source}/{source}_sectors_removed.csv`；
  - `{source}/{source}_concept_stocks_removed.json`；
- 重算主映射文件的统计字段，并更新 `data/data_sources.csv` 中对应数据源的 `last_count`；
- 规则文件为空、或没有规则命中时，程序不做任何修改（幂等）。

## 2. 相关文件

| 文件 | 作用 |
| --- | --- |
| `backend/data/ths/ths_filters.json` | 同花顺筛选规则（内置 3 条规则：删除 同花顺出海50、同花顺漂亮100、同花顺中特估100） |
| `backend/data/tdx/tdx_filters.json` | 通达信筛选规则（内置 4 条规则：删除 通达信88、含H股、含B股、含GDR） |
| `backend/data/kaipanla/kaipanla_filters.json` | 开盘啦/开盘红筛选规则（内置 `region` 规则） |
| `backend/app/services/concept_filter.py` | 规则加载、匹配、清洗、被删文件合并的核心实现 |
| `backend/scripts/apply_concept_filters.py` | 命令行入口（支持 `--source`、`--dry-run`） |
| `backend/data/{source}/{source}_sectors.csv` | 主概念集合文件（筛选后保留的概念） |
| `backend/data/{source}/{source}_concept_stocks.json` | 主概念映射文件（筛选后保留的概念与股票关联） |
| `backend/data/{source}/{source}_sectors_removed.csv` | 被移出的概念行（合并累计） |
| `backend/data/{source}/{source}_concept_stocks_removed.json` | 被移出的概念及成分股、受影响股票（合并累计） |

其中 `{source}` 取值为 `ths`、`tdx`、`kaipanla`。

## 3. 规则文件结构

```json
{
  "source": "kaipanla",
  "source_name": "开盘啦/开盘红",
  "description": "规则文件说明（自由文本）",
  "match_help": {
    "codes": "概念代码精确匹配列表",
    "names": "概念名称精确匹配列表",
    "name_contains": "概念名称包含任意关键词即匹配",
    "name_regex": "概念名称正则匹配列表（re.search）",
    "logic": "同一条规则内以上任意一项命中即匹配（OR）；多条规则之间也是任意一条命中即移除"
  },
  "rules": [
    {
      "id": "region",
      "enabled": true,
      "description": "删除地域类概念（省份/城市/区域/自贸区等）",
      "match": {
        "codes": ["801457", "801211"],
        "names": ["武汉", "新疆"],
        "name_contains": ["自贸区"],
        "name_regex": ["^.*概念$"]
      }
    }
  ]
}
```

### 3.1 字段说明

顶层：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `source` | string | 建议 | 数据源标识：`ths` / `tdx` / `kaipanla` |
| `source_name` | string | 否 | 数据源中文名，仅用于展示 |
| `description` | string | 否 | 规则文件说明，程序不解析 |
| `match_help` | object | 否 | 匹配字段帮助说明，程序不解析 |
| `rules` | array | 是 | 筛选规则数组，空数组表示不做筛选 |

单条规则：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `id` | string | 建议 | 规则唯一标识，用于输出与记录（缺省为 `unnamed`） |
| `enabled` | bool | 否 | 默认 `true`；设为 `false` 时跳过该规则 |
| `description` | string | 否 | 规则说明，写入 `filtering` / `rules` 摘要 |
| `match` | object | 是 | 匹配条件，不能为空；支持以下字段 |

`match` 支持的匹配字段：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `codes` | string / string[] | 概念代码精确匹配（与概念 `code` 完全相等） |
| `names` | string / string[] | 概念名称精确匹配（与概念 `name` 完全相等） |
| `name_contains` | string / string[] | 概念名称包含任意关键词即命中（不区分大小写，`casefold` 比较） |
| `name_regex` | string / string[] | 概念名称正则匹配（`re.search`，建议用 `^...$` 做完整匹配） |

字符串或字符串数组均可；空字符串会被忽略。

## 4. 匹配语义

1. 只执行 `enabled` 不为 `false` 且 `match` 非空的规则；
2. 同一条规则内，`codes`、`names`、`name_contains`、`name_regex` 任意一项命中即视为匹配（OR）；
3. 多条规则之间，任意一条规则命中即移除（OR）；一只概念只记录最先命中的那条规则；
4. 若 `match` 为空（四个字段都没有有效值），程序会报错并停止，避免误删全部概念；
5. `name_regex` 写法非法时会报错并指出规则 id 与错误原因；
6. 规则文件不存在、JSON 格式错误、或主数据 CSV 与 JSON 的概念代码集合不一致时，程序报错并停止，不写入任何文件。

## 5. 执行流程

程序入口：`scripts/apply_concept_filters.py`，核心函数：`app/services/concept_filter.py` 的 `apply_filters_to_source()`。

1. **读取规则**：读取 `data/{source}/{source}_filters.json`，编译所有启用规则；
   - 没有启用规则 → 返回 `no_rules`，不做任何修改。
2. **加载主数据**：读取 `data/{source}/{source}_sectors.csv` 与 `data/{source}/{source}_concept_stocks.json`，校验两边概念代码集合一致。
3. **匹配筛选**：遍历 `concepts`，按规则拆分出保留概念与被移除概念；记录命中的规则摘要；
   - 没有命中 → 返回 `no_matches`，不做任何修改。
4. **计算变化**：
   - 被移除概念在 CSV 中的行；
   - 保留概念行；
   - 被移除概念的关系数（优先 `stock_count`，其次 `total_count`，否则 `len(stocks)`）。
5. **`--dry-run`**：只输出命中概念与关系数，不写任何文件，到此结束。
6. **合并被删文件**：
   - 读取已有 `{source}/{source}_sectors_removed.csv` / `{source}/{source}_concept_stocks_removed.json`；
   - 将本次命中的概念按 `code` 去重合并进已有被删内容（多次运行累计，不覆盖之前移出的概念）；
   - 根据合并后的被删概念重建被删股票视图。
7. **更新主映射 JSON**：
   - 删除 `concepts` 中命中的概念；
   - 若存在反向 `stocks`：逐只股票从 `concepts` 名称列表中移除命中概念名，重算 `concept_count`；
   - 重算统计字段（见第 6 节）；
   - 写入 `filtering` 统计信息，移除旧的 `cleaning` 字段。
8. **写文件顺序**：先写被删文件（`*_removed.csv` / `*_removed.json`），再覆盖主文件（`{source}/{source}_sectors.csv` / `{source}/{source}_concept_stocks.json`），全部采用 `.tmp` + `os.replace` 原子写入，避免中途失败丢数据。
9. **更新数据源登记**：调用 `FileStore.update_data_source(source, last_count=保留概念数)`，更新 `data/data_sources.csv`。

## 6. 文件变化详解

### 6.1 主概念集合 `{source}/{source}_sectors.csv`

- 删除命中概念的行，其余行保持原顺序；
- 19 列结构不变（`SECTOR_FIELDS`：`source,source_name,category,code,name,change_percent,...,constituent_count,...,extras,fetched_at`）。

### 6.2 主映射 `{source}/{source}_concept_stocks.json`

- `concepts`：删除命中概念，保留其余概念（含各自的 `stocks` 列表与原有字段）；
- `stocks`（若存在）：每只股票的 `concepts` 移除命中概念名，`concept_count = len(concepts)`；
  - 若某只股票只属于被删概念，仍保留在 `stocks` 中，`concept_count` 为 0、`concepts` 为空数组；
- 统计字段重算：
  - `updated_at`：本次执行时间；
  - `concept_count = len(保留概念)`；
  - `total_stock_links = sum(保留概念的关系数)`；
  - `stock_count`（若存在）= `len(stocks)`（股票总数不变）；
  - `stock_with_concept_count`（若存在）= `concept_count > 0` 的股票数；
  - `stock_without_concept_count`（若存在）= `concept_count == 0` 的股票数；
  - 同花顺字段（若存在）：`complete_concept_count = 保留概念中 complete=true 的数量`，`incomplete_concept_count = 保留概念数 - complete_concept_count`，`finished_concept_count = complete_concept_count`；
  - `filtering`（新增）：

```json
{
  "updated_at": "2026-12-17T13:xx:xx+08:00",
  "rules_file": "kaipanla_filters.json",
  "rules": [{"id": "region", "description": "删除地域类概念（省份/城市/区域/自贸区等）"}],
  "last_run_removed_concept_count": 32,
  "last_run_removed_stock_link_count": 5969,
  "total_removed_concept_count": 32,
  "total_removed_stock_link_count": 5969,
  "affected_stock_count": 4171
}
```

### 6.3 被删概念 `{source}/{source}_sectors_removed.csv`

- 被移出的概念行，列结构与主文件完全一致；
- 多次运行按 `code` 去重合并（已有行保留，新命中行追加）。

### 6.4 被删映射 `{source}/{source}_concept_stocks_removed.json`

```json
{
  "source": "kaipanla",
  "source_name": "开盘啦/开盘红",
  "source_url": "...",
  "trade_date": "2026-12-17",
  "removed_reason": "filter_rules",
  "removed_reason_desc": "按筛选规则文件移出的概念",
  "rules": [{"id": "region", "description": "删除地域类概念（省份/城市/区域/自贸区等）"}],
  "updated_at": "...",
  "removed_concept_count": 32,
  "removed_stock_link_count": 5969,
  "affected_stock_count": 4171,
  "concepts": [
    {
      "code": "801457",
      "name": "武汉",
      "stock_count": 63,
      "stocks": [{"code": "000xxx", "name": "xxx", "market": "sz"}]
    }
  ],
  "stocks": [
    {
      "code": "000xxx",
      "name": "xxx",
      "market": "sz",
      "removed_concept_count": 1,
      "concepts": ["武汉"]
    }
  ]
}
```

- `concepts`：累计被移出的概念及完整成分股；
- `stocks`：根据累计被移出概念重建的受影响股票视图，`concepts` 只列出被移出的概念名；
- `removed_concept_count`、`removed_stock_link_count`、`affected_stock_count` 为累计值。

## 7. 如何添加筛选条件

直接编辑 `backend/data/{source}/{source}_filters.json` 的 `rules` 数组，然后运行程序。示例：

```json
{
  "id": "remove-example",
  "enabled": true,
  "description": "删除示例概念",
  "match": {
    "codes": ["801457"],
    "names": ["武汉", "新疆"],
    "name_contains": ["自贸区"],
    "name_regex": ["^.*概念$"]
  }
}
```

- 只想按名称关键词批量删除：只写 `name_contains`；
- 只想删除明确列出的概念：写 `codes` 或 `names`（建议同时写，便于人工核对）；
- 想暂时停用某条规则：把该规则的 `enabled` 改为 `false`，无需删除规则内容；
- 多条规则可以分别设置 `id` 与说明，命中时 `filtering.rules` 会记录命中的规则摘要。

运行命令（在 `backend` 目录下）：

```powershell
# 处理全部三个数据源
python scripts/apply_concept_filters.py

# 只处理指定数据源
python scripts/apply_concept_filters.py --source ths
python scripts/apply_concept_filters.py --source tdx
python scripts/apply_concept_filters.py --source kaipanla

# 只检查会命中哪些概念，不写任何文件
python scripts/apply_concept_filters.py --source kaipanla --dry-run
```

典型工作流：

1. 运行对应的 `fetch_*` 脚本获取原始数据；
2. 在 `{source}/{source}_filters.json` 中添加/调整筛选条件；
3. 先 `--dry-run` 确认命中概念清单；
4. 去掉 `--dry-run` 正式执行，主文件剔除命中内容，被删内容进入 `*_removed` 文件；
5. 后续再次添加规则并执行时，新命中的内容会追加合并到 `*_removed` 文件。

## 8. 当前内置规则与结果

- `ths_filters.json`：内置 3 条规则 `remove-ths-overseas50`（同花顺出海50）、`remove-ths-beautiful100`（同花顺漂亮100）、`remove-ths-zhongtegu100`（同花顺中特估100）；当前结果：移出 3 个概念、250 条关系、影响 213 只股票；主文件 348 个概念 / 64503 条关系；被删文件累计 3 个概念 / 250 条关系 / 213 只受影响股票；
- `tdx_filters.json`：内置 4 条规则 `remove-tdx88`（通达信88）、`remove-h-share`（含H股）、`remove-b-share`（含B股）、`remove-gdr`（含GDR）；当前结果：移出 4 个概念、393 条关系、影响 366 只股票；主文件 265 个概念 / 41054 条关系（有概念 5380 只、无概念 207 只）；被删文件累计 4 个概念 / 393 条关系 / 366 只受影响股票；
- `kaipanla_filters.json`：内置 `region` 规则（32 个地域概念代码 + 32 个名称）：
  - 来源：开盘啦官方地域板块（`RealRankingInfo`，`ZSType=6`，50 个）中出现在 717 个概念里的 27 个，加上补充的 5 个省/市/自贸区概念（湖南、成都市、杭州、黑龙江自贸区、福建自贸区）；
  - 当前结果：开盘啦主文件 685 个概念 / 84558 条关系；被删文件累计 32 个概念 / 5969 条关系 / 4171 只受影响股票。

## 9. 注意事项

- 主文件不会自动恢复已移出的概念；被删内容只累计保存在 `*_removed` 文件中。如需从原始数据重新开始，重新运行对应 `fetch_*` 脚本生成原始数据，再运行 `apply_concept_filters.py`；
- 被删文件采用“合并累计”策略：已有被删概念不会因本次未命中而消失；
- 筛选只删除概念及概念-股票关联，不删除 `stocks` 中的股票条目（股票仍保留，只是 `concepts` 减少）；
- 执行前会校验主数据 CSV 与 JSON 的概念代码集合一致，不一致会直接报错，避免写坏数据；
- 规则文件中的 `source` / `source_name` / `description` / `match_help` 仅用于说明，程序按命令行指定的 `--source` 选择文件。

## 10. 后续扩展位置

如需新增筛选能力（例如按 `category`、`extras`、股票数量阈值等筛选，或新增“重命名”“合并”等动作），可在以下位置扩展：

1. `app/services/concept_filter.py` 的 `_compile_rule()`：解析新的 `match` 字段并做校验/预编译；
2. `app/services/concept_filter.py` 的 `concept_matches()`：增加新字段的匹配判断；
3. 如需新动作（非删除），在 `apply_filters_to_source()` 中按 `rule["action"]` 分支处理，并同步扩展被删/被改文件的输出结构；
4. 更新本文件与 `backend/README.md`、`docs/ARCHITECTURE.md`，并在 `{source}/{source}_filters.json` 的 `match_help` 中补充说明。
