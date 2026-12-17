# TASK-013：实现开盘啦/开盘红概念板块数据源（概念列表 + 全 A 股所属概念映射）

## 基本信息

| 字段 | 内容 |
| --- | --- |
| 编号 | TASK-013 |
| 日期 | 2026-12-17 |
| 发起人 | 用户 |
| 状态 | 已完成 |
| 关联提交 | 无（未授权提交，改动保留在工作区） |

## 需求描述

> 好了，现在进行第三个后台数据源的功能实现。数据源呢，叫做开盘红，或者叫做开盘啦。……你同样是给我先测试。测试如果成了之后，再写成一些后台的固定程序。你先测试各种方法，看能不能获得这个数据源。……目的呢就和这个……从数据源获得，和同花顺和通达信一样。首先获得……所有的概念信息、概念列表，或者你或者是概念结合吧……以及这个 APP 规定的这个概念下都有哪些股票？就和我们之前的是一样的。

## 背景与约束

- 背景：同花顺（TASK-003/004）、通达信（TASK-009）概念板块与映射均已实现；`kaipanla.py` 原为预留占位。
- 目标：先调研/测试可用获取方式，成功后实现可复用的后台模块与脚本，产出概念集合文件 `kaipanla_sectors.csv` 与概念↔股票映射文件 `kaipanla_concept_stocks.json`。
- 约束：遵循 `AGENTS.md` 全量留档、先读后改、最小改动；不提交/推送；不新增第三方依赖（仅标准库）。

## 解决方案

- 选型：使用**开盘啦 App 公开 HTTP 接口**（免费、无需登录、无需 Token）：
  1. `GetInterviewsByDateStock`（`c=StockLineData`，`Type=2`，域名 `apphwshhq.longhuvip.com`）分页获取全市场 A 股清单（代码、名称）；
  2. `GetConceptJXBKw23`（`c=StockF10Basic`，域名 `apparticle.longhuvip.com`）逐只获取个股全部概念/板块标签（`CCode`/`CName`，代码 801xxx/803xxx）；
  3. 反向聚合得到概念 → 成分股与股票 → 所属概念双向映射。
- 放弃方案：官网 `www.kaipanla.com`（仅下载落地页无接口）；题材库 `c=Theme`（另一套题材数据且需关键词/ID）；`ZhiShuStockList_W8`（需登录 Token，Token=0 报 1020）；`RealRankingInfo`（仅 243 个活跃板块，不完整）。
- 实现文件：
  - `backend/app/data_sources/sector/kaipanla.py`：`fetch_kaipanla_stock_universe()`、`fetch_stock_concepts()`、`fetch_kaipanla_concept_stock_mapping()`、`KaipanlaSectorDataSource`（`implemented=True`）；
  - `backend/scripts/fetch_kaipanla_sectors.py`：生成 `data/kaipanla_sectors.csv` 并更新 `data/data_sources.csv`；
  - `backend/scripts/fetch_kaipanla_concept_stocks.py`：生成 `data/kaipanla_concept_stocks.json`。

## 详细步骤

1. 调研：连通性测试（官网、App 域名）、官网 JS 分析、公开接口文档（Apifox、GitHub 开源项目 KPL-post / LowellLee/kpl / kaipanla-data-parser / plate-rotation-skill 等），确认接口参数与 Dalvik UA 要求。
2. 测试接口：验证 `GetConceptJXBKw23` 免登录可用并返回完整个股概念标签；验证 `GetInterviewsByDateStock` 可获取全市场 5577 只 A 股；验证 Theme/RealRankingInfo/ZhiShuStockList_W8 等不可行或不适用。
3. 批量验证：抽样 60 只（0.56s，321 概念），再全量试抓 5587 只（19.1s、0 失败、717 概念、90604 条）。
4. 编码实现：新增 `kaipanla.py` 与两个抓取脚本；更新 `data_sources.csv` 登记信息、`test_sector_sources.py` 注释。
5. 运行生成数据并校验：`kaipanla_concept_stocks.json` 与 `kaipanla_sectors.csv` 均为 717 概念；全 A 股 5577 只（上证 2314、深证 2904、北证 359），有概念 5576 只、无概念 1 只（300899 上海凯鑫）；关系 90527 条，正反向计数一致。
6. 文档同步：`backend/README.md` 新增“开盘啦/开盘红数据源说明”完整章节，更新 `README.md`、`docs/ARCHITECTURE.md`；登记本任务与命令台账。

## 结果描述

- 实际产出：
  - `backend/data/kaipanla_sectors.csv`：717 条概念板块（19 列结构与其他数据源一致）；
  - `backend/data/kaipanla_concept_stocks.json`：概念 → 成分股、全部 A 股 → 所属概念双向映射；
  - `backend/data/data_sources.csv`：`kaipanla` 行 `status=enabled`、`last_count=717`、`last_fetched_at=2026-12-17T12:26:25+08:00`。
- 验证方式与结论：两个脚本实际运行成功；校验 concepts 与 stocks 双向关系计数均为 90527、概念代码/名称均唯一；`FileStore.load_sectors()` 汇总 1337 条（ths 351 + tdx 269 + kaipanla 717）。

## 遗留问题 / 后续建议

- 开盘红 App 是否完全共用开盘啦同一套接口未单独抓包验证；本次仅验证开盘啦 App 接口。
- 开盘啦概念标签包含概念、地域、风格、财报等类型，本数据源与 App 展示一致，未做二次过滤。
- 本次改动尚未提交，待用户授权后执行 `git add` / `git commit` / `git push`。
