# TASK-002：三类数据库文件与板块数据源获取（同花顺实现、通达信/开盘啦预留）

## 基本信息

| 字段 | 内容 |
| --- | --- |
| 编号 | TASK-002 |
| 日期 | 2026-12-16 |
| 发起人 | 用户 |
| 状态 | 已完成 |
| 关联提交 | 见 `git log`（提交说明：`feat: add file database and sector data sources with THS crawler`） |

## 需求描述

> 后台有一个数据库，这个数据库就是几个文件。这些文件包括三类：
> - 数据源信息
> - 个股信息
> - 板块信息
> 你先写一个程序。写一个测试程序。这个测试程序干嘛的？这这也是测测试。三方面的数据。看你能不能获得。因为所有的所有的东西。都是要通过数据。来支持获得的。第一个 就是 获取通达信的 是是，板块数据信息。第二个。测试呢，就是获取。同花顺的板块 数据信息 第三个 就是获取，开盘啦。或者开盘红。所定义的板块数据信息。
> 你先预留上这些位置。程序位置：
> - 后端数据源获取
> - 价格这些都可以叫成“后端数据源获取”这个程序。你干脆叫成这样吧。然后咱们一个一个来测试。测试可以叫这个程序为“后端数据源获取”。或者价格干脆叫成这样吧。获取板块信息。分为三个不同的小部分：
> - 一个是同花顺的；
> - 一个是通达信的；
> - 一个是开盘啦或者开盘红的。
> 预留好之后，先写第一个同花顺的板块信息爬取、获取并保存这个程序。

> （更正：按用户后续要求，TASK-003 已将三类数据文件由 JSON 简化为 CSV，当前实现见 TASK-003。）
> （更正：TASK-004 起同花顺数据源固定为 https://q.10jqka.com.cn/gn/，仅获取概念板块全部 390 个，原行业板块抓取已移除。）

## 背景与约束

- 背景：`backend/` 需要落地"文件即数据库"的设计（数据源信息、个股信息、板块信息三类文件），并为三个板块数据源预留位置。
- 约束：
  - 程序放在后端数据源获取模块下，按同花顺、通达信、开盘啦/开盘红三个子部分组织。
  - 先只实现同花顺的板块信息爬取、获取并保存；另外两个仅预留。
  - 遵守 `AGENTS.md`：本次全部探索命令、失败尝试与结果均记录到 `COMMANDS.md` 与本文件。

## 解决方案

### 1. 文件型数据库

在 `backend/data/` 下建立三个 JSON 文件：

| 文件 | 类别 | 初始内容 |
| --- | --- | --- |
| `data_sources.json` | 数据源信息 | `ths`（enabled）、`tdx`（reserved）、`kaipanla`（reserved），字段含 source_url、last_fetched_at、last_count、last_error |
| `stocks.json` | 个股信息 | 预留空列表 |
| `sectors.json` | 板块信息 | `sources` 按数据源 id 存放最近一次抓取结果 |

由 `backend/app/storage/file_store.py` 的 `FileStore` 统一读写，使用 UTF-8、临时文件 + `os.replace` 原子写入；`save_sector_items()` 保存板块数据后会同步更新 `data_sources.json` 的获取时间、条数与状态。

### 2. 板块数据源模块

目录 `backend/app/data_sources/sector/`：

- `base.py`：`SectorInfo` 统一模型（source/code/name/category/change_percent/total_volume/total_amount/net_inflow/up_count/down_count/avg_price/constituent_count/领涨股信息/extra）与 `SectorDataSource` 抽象基类（`source_id`、`source_name`、`implemented`、`fetch_sectors()`）。
- `ths.py`：`ThsSectorDataSource`（同花顺，已实现）。
- `tdx.py`：`TdxSectorDataSource`（通达信，预留，`implemented = False`）。
- `kaipanla.py`：`KaipanlaSectorDataSource`（开盘啦/开盘红，预留，`implemented = False`）。
- `__init__.py`：`get_sector_sources()` 返回三个数据源的注册表。

未引入新第三方依赖：同花顺抓取仅使用 Python 标准库 `urllib`、`html.parser`、`re`、`json`。

### 3. 同花顺抓取方案（含取舍）

- 行业板块：`https://q.10jqka.com.cn/thshy/` 服务端渲染表格（GBK），共有 2 页、90 个行业；分页使用非 AJAX 地址 `/thshy/index/field/199112/order/desc/page/{n}/`。解析序号、板块、涨跌幅、总成交量（万手）、总成交额（亿元）、净流入（亿元）、上涨/下跌家数、均价、领涨股及最新价/涨跌幅。
- 概念板块：概念页 `https://q.10jqka.com.cn/gn/` 表格分 39 页，但 AJAX 接口返回 401（chameleon 校验），且短时间连续翻页到第 6 页起会被返回 chameleon 校验页（HTTP 200、仅 192 字节 JS 跳转）。
- **最终方案**：概念列表改用概念首页内嵌的 `gnSection` JSON（一次返回全量 294 个概念，含 `platecode`、`platename`、`cid`、涨跌幅 `199112`、净流入 `zjjlr`、`zfl`），再用首页表格补充最新概念的上市日期、驱动事件、成分股数量、领涨股；表格中出现但 `gnSection` 未收录的新概念（如 309274）单独补充。用 `_is_challenge_page()` 识别校验页并抛出明确错误，避免静默截断。
- 备选方案：执行 chameleon JS 计算 `hexin-v` cookie 以突破分页限制——实现复杂且易失效，被放弃；使用第三方爬虫库/浏览器自动化——超出本次最小实现范围，被放弃。

### 4. 脚本入口

- `backend/scripts/test_sector_sources.py`：依次测试同花顺、通达信、开盘啦/开盘红；输出成功/预留/失败与样例，最后打印结果汇总；`--source` 选择单个数据源，`--save` 将成功数据保存入库；任一数据源失败返回码 1（预留不计为失败）。
- `backend/scripts/fetch_ths_sectors.py`：同花顺板块获取并保存程序，抓取成功后写入 `data/sectors.json`、更新 `data/data_sources.json`；失败时把错误写入 `last_error` 并返回码 1。

## 详细步骤

1. **环境探索**：
   - 首次 `python --version` 不可用（仅 Microsoft Store 占位别名）；本轮继续搜索常见路径，发现 `C:\Users\CR\miniconda3\python.exe`（Python 3.14.10），并有 `winget`。
   - 检查 miniconda 包：已有 `httpx`、`requests`，无 `fastapi`、`bs4`、`lxml`、`pandas`。
   - 为验证后端，使用 miniconda 创建 `backend/.venv` 并安装 `requirements.txt`，成功（fastapi 0.168.1、pydantic 2.14.4）。
2. **同花顺接口探测**：
   - `curl` 获取 `https://q.10jqka.com.cn/thshy/`：200，63958 字节，GBK 编码，页面含"同花顺行业一览表"表格，分页 `page_info">1/2`，两页共 90 个行业。
   - `curl` 获取 `https://q.10jqka.com.cn/gn/`：200，103559 字节，分页 `1/39`，每页 10 行；页面内嵌 `gnSection` JSON，共 294 个概念且各页内容一致。
   - 尝试 AJAX 分页 `/index/field/.../page/2/ajax/1/`：返回 401 与 chameleon JS 跳转页，放弃。
   - 尝试非 AJAX 分页 `/.../page/2/`：行业、概念均返回 200 正常表格。
3. **创建数据库文件与存储层**：写入 `backend/data/*.json` 初始文件与 `app/storage/file_store.py`，同步更新 `app/storage/__init__.py`。
4. **实现板块数据源**：编写 `sector/base.py`、`tdx.py`、`kaipanla.py`、`__init__.py`，以及 `sector/ths.py`。
5. **编写脚本**：`scripts/test_sector_sources.py`、`scripts/fetch_ths_sectors.py`。
6. **首次测试（发现问题）**：
   - 运行 `scripts/test_sector_sources.py`：同花顺返回 140 条（industry=90、concept=50），耗时 20.1s。
   - 排查：临时调试脚本逐页检查概念页 1~5 正常（各 10 条），第 6~39 页返回 192 字节 chameleon 校验页；原解析器未识别校验页，静默返回 0 行，导致概念只拿到前 50 条。
   - 进一步调试确认 `gnSection` 在 1~5 页均包含全部 294 个概念及行情字段，据此修改 `ths.py`：概念列表改为 `gnSection` 全量解析 + 首页表格补充字段 + 新增概念补充；增加 `_is_challenge_page()` 检测。
7. **复测（通过）**：运行 `scripts/test_sector_sources.py`：ths 成功 388 条（concept=298、industry=90），耗时 0.9s；tdx、kaipanla 均显示"预留（未实现）"。
8. **获取并保存**：运行 `scripts/fetch_ths_sectors.py`，成功保存 388 条到 `backend/data/sectors.json`，并更新 `backend/data/data_sources.json`（ths 的 `last_fetched_at`、`last_count=388`、`last_error=null`）。
9. **数据校验**：检查 `sectors.json` 结构：`counts_by_category={'concept': 298, 'industry': 90}`，行业样例 `881267 能源金属` 字段完整，概念样例 `300188 移动支付` 含 `extra.quote_code=885333`；文件大小：sectors 约 245KB、data_sources 约 1.4KB、stocks 127B。
10. **后端验证**：`from app.main import app` 成功；临时启动 uvicorn（8123 端口）验证 `/health` 返回 `{"status":"ok"}`、`/api/v1/stocks/quotes` 返回示例行情。
11. **清理与文档**：删除临时调试脚本与页面缓存；更新 `README.md`、`docs/ARCHITECTURE.md`、`AGENTS.md` 目录树、`TASKS.md`、`COMMANDS.md`；提交并推送到远程。

### 涉及的新增文件

- `backend/data/data_sources.json`、`stocks.json`、`sectors.json`
- `backend/app/storage/__init__.py`、`file_store.py`
- `backend/app/data_sources/sector/base.py`、`ths.py`、`tdx.py`、`kaipanla.py`、`__init__.py`
- `backend/scripts/test_sector_sources.py`、`fetch_ths_sectors.py`

## 结果描述

- 文件型数据库三类文件已建立，`data/sectors.json` 已保存同花顺板块数据 388 条（行业 90、概念 298）。
- 测试程序可一次测试三个数据源：同花顺成功获取，通达信、开盘啦/开盘红正确标记为预留。
- 同花顺抓取脚本可独立运行并保存数据，同时回写数据源信息。
- 后端 FastAPI 应用可正常导入并响应现有接口。

## 遗留问题 / 后续建议

- 通达信、开盘啦/开盘红板块数据源待实现（当前为占位类，测试程序显示"预留（未实现）"）。
- 个股信息文件 `stocks.json` 暂无写入程序，待个股数据源接入。
- 同花顺概念板块仅首页表格能补充上市日期、驱动事件、成分股数量、领涨股，其余概念的这些字段为空；4 个新增概念在 `gnSection` 中缺少行情字段（change_percent 为 null）。
- 同花顺对高频翻页有 chameleon 校验，若后续需要抓取概念明细/成分股需处理 cookie 校验。
- 板块数据尚未通过 API 暴露给前端，可按需新增 `/api/v1/sectors` 接口。
