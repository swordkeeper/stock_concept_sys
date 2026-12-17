# TASK-009：实现通达信概念板块与全 A 股所属概念映射（第二个后台功能）

## 基本信息

| 字段 | 内容 |
| --- | --- |
| 编号 | TASK-009 |
| 日期 | 2026-12-17 |
| 发起人 | 用户 |
| 状态 | 已完成 |
| 关联提交 | 无（未授权提交，改动保留在工作区） |

## 需求描述

> 类似于获得同花顺的这个结果……你现在开始进行 第二个后台功能。就是获取 通达信的 概念板块……首先呢，和之前一样，先获得一个所有的概念板块信息的 一个文件。然后写一个后台程序可以让我复用……这个程序运作运行一次。它会获取板块的所有板块信息：
> - 首先，只获得所有存在的概念都有哪些，通过通达信获得这些所有的概念。然后挨个把市场上所有的股票，也就是 A 股，包括上证、深证、创业、科创、北证等所有出现在 A 股市场上的这些股票的概念的所属概念都拿到，并保存和之前一样。
> - 你可以试试从网上免费的、不用登录的方式，看看能不能获得通达信的这个。如果不行，再试试通过通达信 TQ。
> - 最终要有一个所有概念的集合文件，还有一个就是股票和所属概念之间的映射文件（每个概念包含哪些股票，或者每个股票包含哪些概念，都可以）。

## 背景与约束

- 背景：同花顺数据源已完成（概念列表 351 个存于 `sectors.csv`，成分股映射存于 `concept_stocks.json`）；通达信数据源此前仅预留 `tdx.py`。
- 约束：优先免费、免登录方式；遵循项目分层（`data_sources/sector/` + `scripts/` + `FileStore`）；不提交/推送；按 `AGENTS.md` 留档。

## 解决方案

- 选型：直接使用**通达信行情服务器 TCP 协议**（默认端口 7709）获取数据，仅用 Python 标准库（`socket`/`struct`/`zlib`）实现最小客户端，不依赖 pytdx/pandas 或本地通达信客户端。
  - 概念板块：下载服务器上的 `block_gn.dat` 并解析板块名与成分股代码；
  - 全 A 股名单：使用新版 `stock_list` 协议（类型 `0x044d`，支持北交所）分页获取深、沪、北三市场证券列表，按 A 股代码前缀筛选。
- 思路：调研阶段先用 pytdx 验证协议可行性，确认可行后把所需协议命令在项目内用标准库重新实现，避免新增第三方依赖；两个脚本分别生成“概念集合”和“股票-概念映射”，可独立复用。
- 取舍与备选方案：
  - 本地通达信安装目录 `E:\dbtdx` 无 `block_gn.dat` 且数据为 2026-03 的旧数据，不适合作为可复用数据源，放弃；
  - pytdx 旧版 `get_security_list` 不支持北交所（`market=2` 超时），且会因个别证券名称 GBK 解码失败抛异常；改用新版 `0x044d` 协议并自行容错解码；
  - 尝试用本地 `tdxzs.cfg` 把概念名映射为 880xxx 代码，仅 233/269 匹配，放弃；通达信概念板块无数字代码，确定以板块名作为 `code`；
  - 未使用通达信 TQ：免费免登录的行情服务器协议已能满足全部需求。

## 详细步骤

1. 探索过程：
   - 查看本地 `E:\dbtdx`（通达信数据目录）：无 `block_gn.dat`，仅有 `cloud_cfg/GN_*.xml`、`cloud_dax/*.sp`、`tdxzs.cfg` 等本地文件且较旧；
   - 测试 20 个通达信行情服务器 TCP 连通性：`115.238.56.198`、`115.238.90.165`、`60.12.136.250`、`180.153.18.170`、`60.191.117.167` 的 7709 端口可连通；
   - 在 `backend/.venv` 安装 `requirements.txt` 与 `pytdx 1.72` 做协议验证；
   - 用 pytdx 获取 `block_gn.dat` 元信息：`size=757083`；三市场证券数量：深圳 24992、上海 28109、北京 398；
   - 发现 pytdx `get_and_parse_block_info` 分块请求传总大小导致重复数据（1484166 字节、解析错乱）；改为按 `min(30000, size-start)` 分块后正确得到 757083 字节、269 个板块、41447 条关系；
   - 发现旧版 `get_security_list` 问题：上海第 1 页因证券名称 GBK 解码异常抛错；北京市场（market=2）所有可达服务器均超时；WebSearch/WebFetch 与 `tdxlite` 协议文档确认 pytdx 旧接口不支持北交所，新版 `stock_list`（`0x044d`）协议支持；
   - 实现新版 `stock_list` 协议测试：北京 398 条（其中 `920xxx` 361 只为股票，其余为指数/债券）；深沪列表完整获取；
   - 分析代码前缀：深市含新代码段 `302`（`302132 中航成飞`），确定 A 股前缀规则：深圳 `000/001/002/003/300/301/302`、上海 `600/601/603/605/688/689`、北京 `920`。
2. 试错与修正：
   - 分块大小传参错误 → 改为传入实际分块长度；
   - 旧列表协议解析 GBK 报错 / 不支持北交所 → 改用新版 `0x044d` 协议并 `errors="replace"` 容错；
   - 初次 A 股过滤漏掉 `302132` → 补充 `302` 前缀后未匹配代码为 0。
3. 生成/修改的文件：
   - `backend/app/data_sources/sector/tdx.py`：实现 `TdxHqClient`（TCP 协议客户端：setup 握手、证券数量、证券列表、板块文件下载）、`parse_block_file()`、`fetch_tdx_concept_blocks()`，并将 `TdxSectorDataSource` 从预留改为已实现（269 个概念板块，`constituent_count` 为成分股数，`extra` 记录 `block_type`/`block_file`）。
   - `backend/app/data_sources/sector/tdx_stocks.py`（新增）：`fetch_a_share_stocks()` 获取全部 A 股；`fetch_tdx_concept_stock_mapping()` 生成概念 ↔ 股票双向映射数据。
   - `backend/scripts/fetch_tdx_sectors.py`（新增）：获取通达信概念板块并保存到 `data/sectors.csv`（`source=tdx`）、更新 `data/data_sources.csv`；支持 `--timeout`、`--no-save`。
   - `backend/scripts/fetch_tdx_concept_stocks.py`（新增）：抓取全部概念与全 A 股映射，原子写入 `data/tdx_concept_stocks.json`；支持 `--timeout`、`--retries`、`--output`、`--no-save`。
   - `backend/scripts/test_sector_sources.py`：`timeout` 设置改为对所有带该属性的数据源生效。
   - `backend/data/data_sources.csv`：更新 `tdx` 行的 `position`、`source_url`、`description`，脚本运行后 `status=enabled`、`last_count=269`。
   - `backend/data/sectors.csv`：写入 269 条 `source=tdx` 概念板块（原有 351 条 `ths` 保留，共 620 行）。
   - `backend/data/tdx_concept_stocks.json`（新增，约 6.22 MB）：269 个概念、5587 只 A 股、41447 条概念-股票关系，含 `concepts`（概念 → 成分股）与 `stocks`（A 股 → 所属概念）。
   - `README.md`、`backend/README.md`、`docs/ARCHITECTURE.md`：补充通达信数据源说明、目录结构、使用命令与结果数据。
4. 关键实现说明：
   - 请求帧：`0c` + 序号(4) + `01` + 长度(2)×2 + 类型(2) + 请求体；响应 16 字节头 + zlib 可选解压；
   - 板块文件解析：384 字节文件头后 2 字节板块数；每板块 9 字节板块名 + 2 字节成分股数 + 2 字节类型 + 2800 字节代码区（每只 7 字节，最多 400 只）；
   - 失败时自动切换下一个服务器并重试。

## 结果描述

- 实际产出：
  - 概念集合文件：`backend/data/sectors.csv` 中 `source=tdx` 共 **269 个概念板块**（板块名唯一、无空值），并回写 `data/data_sources.csv`；
  - 映射文件：`backend/data/tdx_concept_stocks.json`，全部 A 股 **5587 只**（上证 2319、深证 2907、北证 361），其中有概念 5398 只、无概念 189 只；概念-股票关系 **41447 条**；单概念最多 400 只（通达信 `block_gn.dat` 单板块固定 400 槽位上限），单股最多 47 个概念。
- 验证方式与结论：
  - `python scripts/fetch_tdx_sectors.py --no-save`：269 条、41447 条关系、1.0s；
  - `python scripts/test_sector_sources.py --source tdx`：成功 269 条；
  - `python scripts/fetch_tdx_sectors.py`：保存 269 条到 `sectors.csv`；
  - `python scripts/fetch_tdx_concept_stocks.py`：269 概念、5587 只 A 股、未匹配代码 0 个、2.9s，保存 JSON；
  - 校验脚本：概念名唯一 269、无空名称、概念内无重复股票、`concepts` 与 `stocks` 双向关系 0 处不一致、概念关系总数 41447 与股票概念数总和一致、`sectors.csv` 共 620 行（ths 351 + tdx 269）、`tdx` 行 `constituent_count` 无空值；
  - `compileall` 与 `from app.main import app` 导入通过。
- 说明：通达信概念板块在 `block_gn.dat` 中单个概念最多 400 只（例如“人工智能”在通达信为 400 只，而同花顺为 1088 只），这是通达信板块文件格式的固定容量上限，属于通达信数据本身特征。

## 遗留问题 / 后续建议

- 本次改动尚未提交，待用户授权后执行 `git add` / `git commit` / `git push`。
- 调研时在 `backend/.venv` 中安装了 `pytdx`，仅用于验证，项目代码不依赖它（`requirements.txt` 未修改）。
- 后续如需前端展示，可在 API 层新增通达信概念/映射查询接口；如需把通达信概念与同花顺概念合并/对比，可按名称或成分股重合度做关联分析。
