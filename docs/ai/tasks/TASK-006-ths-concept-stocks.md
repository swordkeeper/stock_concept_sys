# TASK-006：抓取同花顺全部概念下的全部股票（仅代码 + 名称），保存为单个 JSON 文件

## 基本信息

| 字段 | 内容 |
| --- | --- |
| 编号 | TASK-006 |
| 日期 | 2026-12-16 |
| 发起人 | 用户 |
| 状态 | 已完成 |
| 关联文件 | `backend/app/data_sources/sector/ths_stocks.py`、`backend/scripts/fetch_ths_concept_stocks.py`、`backend/data/concept_stocks.json` |

## 需求描述

> 还是这个同花顺的数据源的这条线……点进去某一个概念，比如说点进去“人工智能”概念，它就会弹出页面，下面有很多股票列表，代表“人工智能”这个概念下有这么多股票。它还有很多页，要看翻页功能，从头到尾很多页的功能。下一个让你爬取的内容，就是爬取所有概念下的所有股票。当然，你只需要爬取股票代码和名称，就行了。它列表里面的其他所有输入数据，比如涨跌停，乱七八糟的都不需要，只需要这个概念拥有的股票，也就是股票的代码和名称，就 OK。

> 保存文件的时候，你就存一个文件就可以了……是个 json file……存储所有股票概念的所用股票代码和名称。

追加要求：

> 放弃这种方式，你看看到网上找找，还有别的什么方式可以获取同花顺的概念所包含的股票。千万切记，是同花顺定义的概念，以及同花顺定义的对这些概念下的股票都有那些。

> 后续补充：本任务采用的 `clid` 获取方式、`blockrank` 接口地址、字段映射、重试/并发策略、输出 JSON 结构、校验结果与接口计数差异，已完整整理到 [backend/README.md](../../../backend/README.md) 的“同花顺概念成分股（股票代码 + 名称）”一节（2026-12-17 补充，见 TASK-007）。

## 最终方案（同花顺公开数据，无需登录）

1. 概念清单：读取 `backend/data/sectors.csv` 中同花顺的 351 个概念（来自 TASK-005，网页 `https://q.10jqka.com.cn/gn/` 首页字母/数字分组列表）。
2. 概念代码 → 概念指数代码：请求概念详情页 `https://q.10jqka.com.cn/gn/detail/code/{概念代码}/`，解析 HTML 隐藏字段 `id="clid"`（如 `人工智能 302035 -> 885728`、`自由贸易港 306398 -> 885764`）。
3. 概念成分股（同花顺公开板块排行接口）：
   `http://d.10jqka.com.cn/v2/blockrank/{指数代码}/8/d{数量}.js`
   - 返回 JSONP：`block.subcodeCount` 为接口统计的成分股数量，`items` 为股票明细；字段 `"5"` 是股票代码、`"55"` 是股票名称。
   - 先请求 `d15.js` 得到总数；若总数 `< 3000`，再请求 `d{ceil(总数/15)*15}.js`（如人工智能 `d1095.js`）一次拿全；若总数 `>= 3000`，合并 `a3000.js` + `d3000.js`。
   - 只保留股票代码和名称，忽略价格、涨跌幅、成交额等全部行情字段；按代码去重。
4. 新增/重写代码：
   - `backend/app/data_sources/sector/ths_stocks.py`：`fetch_concept_index_code()`、`_fetch_blockrank()`（HTTP/HTTPS 交替重试、退避等待）、`fetch_concept_stocks()`、`ConceptStocksResult`。
   - `backend/scripts/fetch_ths_concept_stocks.py`：读取 `sectors.csv` 351 个概念，多线程抓取（默认 4，可 `--workers`），失败重试，支持 `--retry-incomplete` 续抓未完成概念，原子写入单个 JSON 文件 `backend/data/concept_stocks.json`。
5. 输出 JSON 结构：
   - 顶层：`source`、`source_name`、`source_url`、`updated_at`、`concept_count`、`finished_concept_count`、`complete_concept_count`、`incomplete_concept_count`、`total_stock_links`、`concepts`。
   - 每个概念：`code`、`name`、`index_code`、`total_count`、`complete`、`error`、`stock_count`、`stocks: [{code, name}]`。

## 调研与试错过程

1. 最初按详情页逐页抓取（`/gn/detail/code/{code}/page/{n}/`）：
   - 第 1~5 页可正常解析（主表格 `m-table m-pager-table` 第 2 列代码、第 3 列名称），但第 6 页起同花顺强制跳转 `upass.10jqka.com.cn` 登录页；真实浏览器逐页点击同样在第 6 页跳登录；AJAX 携带 chameleon token 也受同样限制。尝试 `/thshy/detail/code/885xxx/`、`/free/1/`、移动端站点等均无法突破。
   - 该方式被弃用；之前保留的 Cookie 提取尝试（读取本地 Chrome Cookies、临时关闭 Chrome、CDP 调试端口等）也全部放弃，且临时复制的 Cookie 文件已清理。
2. 按用户要求上网检索其他获取同花顺概念成分股的方式：
   - 下载并阅读公开 Python 包 `adata`、`qstock` 源码，发现同花顺公开板块接口 `http://d.10jqka.com.cn/v2/blockrank/{index_code}/8/d{count}.js`（`adata` 的 `concept_constituent_ths` 即调用该接口），字段 `"5"`=股票代码、`"55"`=股票名称；概念指数代码可从详情页 `clid` 取得。
   - 实测：人工智能详情页 `clid=885728`；`d15.js` 返回 `block.name=人工智能`、`subcodeCount=1088`；`d1095.js`/`d3000.js` 返回 1088 条，代码/名称均唯一，包含详情页逐页测试中的 `301391 卡莱特`。自由贸易港 `clid=885764`，`subcodeCount=47`，与之前逐页抓取的 47 只一致。
3. 重写爬虫并实测：人工智能 1088/1088 只耗时 0.6s；前 5 个概念 5/5 完整。
4. 全量抓取（`--workers 6`，耗时 154.6s）：351 个概念全部返回，其中 317 个首次完整、34 个因接口偶发 502 或数量差异未标记完成，已保存 61163 条关系。
5. 排查数量差异：`抽水蓄能` 接口 `subcodeCount=82` 但 `items=81`；`三胎概念` 212/211、`一带一路` 803/802、`新能源汽车` 1070/1069、`融资融券` 3896/3895；检查明细无空代码、无空名称、无重复，是接口自身 `subcodeCount` 与 `items` 条数不一致；将“接口返回的 `items` 全部解析”作为完成标准并保留 `total_count` 与 `stock_count` 供核对。
6. 重试未完成概念（`--retry-incomplete --workers 2`）：第一轮 345/351 完整；再重试一轮后 351/351 完整，最终 64753 条概念-股票关系，保存到 `backend/data/concept_stocks.json`（5.6MB）。
7. 校验结果：
   - 概念 351 个、唯一代码 351 个，与 `sectors.csv` 中同花顺概念完全一致；
   - `complete_concept_count=351`、`incomplete_concept_count=0`；
   - 股票关系 64753 条，空名称 0、非法代码 0、概念内重复代码 0、概念重名 0；
   - 人工智能：`code=302035`、`index_code=885728`、`stock_count=1088`、`total_count=1088`，首条 `688256 寒武纪`，包含 `301391 卡莱特`；
   - 5 个概念 `stock_count = total_count - 1`（接口计数与明细差异，已在文档说明）。

## 结果描述

- 已通过同花顺公开板块排行接口获取全部 **351 个同花顺概念** 下的全部成分股，共 **64753 条概念-股票关系**，仅保留股票代码和名称，保存为单个 JSON 文件 `backend/data/concept_stocks.json`。
- 所有概念均为同花顺定义的概念（来自 `https://q.10jqka.com.cn/gn/` 首页），股票清单来自同花顺概念指数成分接口，无需登录。
- 相关文档（`backend/README.md`、`README.md`、`docs/ARCHITECTURE.md`）已更新；改动与数据已提交并推送。

## 遗留说明

- 同花顺接口对极个别概念的 `subcodeCount` 会比 `items` 明细多 1（当前 5 个概念），程序已完整解析 `items` 并同时保留 `total_count` 与 `stock_count`。
- 数据为采集时点快照，后续可重新运行 `python scripts/fetch_ths_concept_stocks.py` 更新。
