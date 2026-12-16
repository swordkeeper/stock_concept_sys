# TASK-006：抓取同花顺全部概念下的全部股票（代码 + 名称），保存为单个 JSON 文件

## 基本信息

| 字段 | 内容 |
| --- | --- |
| 编号 | TASK-006 |
| 日期 | 2026-12-16 |
| 发起人 | 用户 |
| 状态 | 进行中（程序已完成；等待用户提供同花顺登录 Cookie 后抓全量） |
| 关联文件 | `backend/app/data_sources/sector/ths_stocks.py`、`backend/scripts/fetch_ths_concept_stocks.py` |

## 需求描述

> 还是这个同花顺的数据源的这条线：你已经扒出所有的概念了吗？对，保存好这种爬取的方式，以后还要用到。下一个人继续这个任务的话，比如点进去某一个概念，比如说点进去“人工智能”概念，它就会弹出页面，下面有很多股票列表，代表“人工智能”这个概念下有这么多股票。它还有很多页，要看翻页功能，从头到尾很多页的功能。下一个让你爬取的内容，就是爬取所有概念下的所有股票。当然，你只需要爬取股票代码和名称，就行了。它列表里面的其他所有输入数据，比如涨跌停，乱七八糟的都不需要，只需要这个概念拥有的股票，也就是股票的代码和名称，就 OK。

> 保存文件的时候，你就存一个文件就可以了……是个 json file……存储所有股票概念的所用股票代码和名称。

## 方案

- 概念清单：读取 `backend/data/sectors.csv` 中同花顺的 351 个概念（来自 TASK-005）。
- 概念详情页：`https://q.10jqka.com.cn/gn/detail/code/{概念代码}/`；翻页地址：`https://q.10jqka.com.cn/gn/detail/code/{概念代码}/page/{页码}/`。
- 解析：主页表格 `table.m-table.m-pager-table` 的 `tbody tr td`，第 2 列股票代码、第 3 列股票名称；总页数取 `span.page_info` 的 `当前页/总页数`（如 `1/109`）。不使用其他行情字段。
- 新增 `backend/app/data_sources/sector/ths_stocks.py`：
  - `parse_stock_table()` 解析代码、名称；
  - `parse_page_info()` 解析页码；
  - `fetch_concept_stocks()` 从第 1 页逐页抓到最后一页，按股票代码去重，返回 `ConceptStocksResult`（含 `complete`、`fetched_pages`、`total_pages`、`stocks`、`error`）。
  - 识别登录/反爬页（主表格不存在）并记录错误；
  - 支持通过参数或环境变量 `THS_COOKIE` 携带同花顺登录 Cookie。
- 新增 `backend/scripts/fetch_ths_concept_stocks.py`：
  - 读取 `sectors.csv` 同花顺概念，逐个抓取；
  - 每抓完一个概念就原子写入单个 JSON 文件 `backend/data/concept_stocks.json`（`concept_count`、`concepts`、每概念 `code/name/total_pages/fetched_pages/complete/error/stock_count/stocks:[{code,name}]`）；
  - 支持 `--concept`、`--limit-concepts`、`--max-pages`、`--interval`、`--cookie`、`--no-save`、`--output`。

## 调研过程与关键发现

1. 确认概念详情页：打开 `https://q.10jqka.com.cn/gn/detail/code/302035/`（人工智能概念），页面标题为概念详情，主表格 `m-table m-pager-table` 每页 10 只，`page_info` 为 `1/109`，翻页链接 `changePage`。
2. 翻页地址测试：`https://q.10jqka.com.cn/gn/detail/code/{code}/page/{n}/` 可用；`page/1` 首页不带 page 参数。
3. 匿名访问上限（重要）：
   - 第 1~5 页正常返回股票表格，且各页股票不同（第 1 页 301391 卡莱特…、第 2 页 002045 国光电器…、第 5 页 688008 澜起科技…）；
   - 第 6 页起返回 192 字节页面，JS 跳转 `//upass.10jqka.com.cn/login?...`；AJAX 地址携带 chameleon token 后第 1~2 页正常，第 3 页起 401/登录；`page/6` 直接访问同样跳登录。
   - 用真实浏览器自动化验证：从第 1 页逐页点击“下一页”，1~5 页（1/109~5/109）均正常，点击第 5 页的“下一页”进入第 6 页时被重定向到 `https://upass.10jqka.com.cn/login?redir=https://q.10jqka.com.cn`。直接访问第 6 页 URL 同样被重定向到登录页。
   - 尝试过 `http/https`、`m.10jqka.com.cn`（404）、`/thshy/detail/code/885728/`（同样第 6 页登录）、`/free/1/` 等变体，均无法突破匿名 5 页限制。
4. 中途曾下载 akshare 包试图参考其实现，用户明确拒绝使用 akshare 等第三方库，已放弃该方向；最终代码只用 Python 标准库。
5. 实测程序：
   - `--concept 自由贸易港 --no-save`：完整抓取 5/5 页，47 只，验证翻页到最后一页正确；
   - `--concept 人工智能 --max-pages 6 --no-save`：抓取 5/109 页、50 只后正确识别“第 6 页起需要登录同花顺”并标记未完成。
6. 由于匿名只能看前 5 页，351 个概念中大量概念股票数超过 50 只，无法在不登录的情况下抓全。已向用户说明并通过选项确认：用户选择“我提供登录 Cookie（推荐）”。等用户提供 Cookie 后，设置 `THS_COOKIE` 重新运行脚本即可抓全所有页并覆盖写入 JSON。

## 当前结果

- 爬虫模块与脚本已写完并自测通过（小概念可抓完整；大概念正确在登录页停止并标记）。
- 文档已同步：`backend/README.md`、`README.md`、`docs/ARCHITECTURE.md`。
- 全量 JSON 尚未生成：需同花顺登录 Cookie；`backend/data/concept_stocks.json` 暂未保留部分结果。

## 后续步骤

1. 用户从已登录同花顺的浏览器复制 Cookie（请求头中的 Cookie 值）提供给 AI，或自行设置环境变量 `THS_COOKIE`。
2. 运行 `python scripts/fetch_ths_concept_stocks.py`，保存完整 `backend/data/concept_stocks.json`。
3. 校验 351 个概念全部 `complete: true`，统计每个概念股票数，提交并推送。
