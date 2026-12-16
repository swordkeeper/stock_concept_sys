# TASK-005：同花顺板块爬虫修正为只抓取首页字母分组的概念板块列表（351 个）

## 基本信息

| 字段 | 内容 |
| --- | --- |
| 编号 | TASK-005 |
| 日期 | 2026-12-16 |
| 发起人 | 用户 |
| 状态 | 已完成 |
| 关联提交 | 见 `git log`（提交说明：`fix: crawl THS homepage letter-grouped concept list only`） |

## 需求描述

> 你的这个爬取程序写错了。我现在让你爬取同花顺所有板块类型，不是让你爬取某一个具体板块下有哪些股票，或者某个股票下有哪些板块。我不是让你爬取这个，我只是让你爬取所有板块类型都是啥。也就是我给你的那个网页地址下的首页列出来的那些，比如 A 到 Z、分分分字母连起来的那部分，A 到 Z 或者啊，反正就是数字，就代表所有板块。你首先写一个程序，能把这一部分爬下来就 OK。

> 后续补充：本任务涉及的首页 HTML 结构、请求方式、解析规则、保存结果与复现命令，已完整整理到 [backend/README.md](../../../backend/README.md) 的“同花顺数据源说明（概念板块列表）”一节（2026-12-17 补充，见 TASK-007）。

## 背景与约束

- 背景：TASK-004 用了"资金流列表 + gnSection + 首页表格"的复杂合并方案，属于过度设计，且混入了行情/资金字段；用户实际只需要 `https://q.10jqka.com.cn/gn/` 首页按字母/数字分组列出的板块名称清单（之前临时识别的图片中 351 个概念即该列表）。
- 约束：只抓取首页分类区概念列表，不抓成分股、不抓个股板块、不抓行情字段；尽量简单。

## 解决方案

- 定位网页首页 HTML 中的 `<div class="category ...">` 区域：包含 6 个 `<div class="cate_group">`，每个有 `<span class="cate_letter">`（`A~E`、`F~J`、`K~O`、`P~T`、`U~Z`、`数字`）及 `<div class="cate_items">` 下的 `<a href=".../gn/detail/code/{code}/">{名称}</a>`。
- 重写 `backend/app/data_sources/sector/ths.py`：
  - 仅请求一次首页 `https://q.10jqka.com.cn/gn/`。
  - 新增 `_CategoryParser(HTMLParser)` 解析 category 区域，按页面顺序输出分组及概念。
  - `parse_concept_categories()` 可单独调用；`ThsSectorDataSource.fetch_sectors()` 返回 `SectorInfo`：`code`、`name`、`category="concept"`、`extra={"group": 分组, "detail_url": 详情地址}`；按代码去重。
  - 解析为空时抛出异常；保留 `_is_challenge_page()` 识别反爬/登录页。
- 删除资金流列表、gnSection、首页表格、分页等全部多余逻辑；`fetch_ths_sectors.py` 去掉 `--interval` 参数。
- 同步更新 `backend/README.md`（同花顺数据来源网页与抓取说明）、`README.md`、`docs/ARCHITECTURE.md`、`backend/data/data_sources.csv`。

## 详细步骤

1. `curl` 获取 `https://q.10jqka.com.cn/gn/`（200，103554 字节），在 GBK 解码后的 HTML 中搜索关键词：`阿尔茨海默`、`A~E`、`F~J`、`U~Z`、`数字` 均存在，确认首页直接内嵌字母分组列表。
2. 查看 `div.category` 片段：结构为 `cate_group > span.cate_letter + div.cate_items > a`，每个链接指向 `/gn/detail/code/{code}/`。
3. 运行临时解析脚本 `probe_cate.py`：category 区域 44465 字节，6 个分组，`A~E 58、F~J 81、K~O 35、P~T 79、U~Z 95、数字 3`，合计 351；351 个 code 与 351 个 name 均唯一，首条为 `308614 阿尔茨海默概念`，末条为 `309055 6G概念` —— 与此前临时图片识别数量一致。
4. 重写 `ths.py` 为仅解析首页分组列表的实现；调整 `scripts/fetch_ths_sectors.py`、`scripts/test_sector_sources.py` 的样例输出为显示分组。
5. 运行 `scripts/test_sector_sources.py`：同花顺成功 351 条（耗时 0.3s），样例 `308614 阿尔茨海默概念 分组=A~E`；tdx/kaipanla 仍为预留。
6. 运行 `scripts/fetch_ths_sectors.py`：同花顺成功 351 条（不重复 351 条，耗时 0.1s），保存到 `backend/data/sectors.csv`，更新 `data_sources.csv`。
7. 校验 CSV：`sectors.csv` 共 352 行（含表头），首行 `308614 阿尔茨海默概念`，尾部 `3D打印`、`5G`、`6G概念`；`data_sources.csv` 中 ths 的 `last_count=351`、`last_error` 为空。
8. 更新文档并登记 TASK-005、COMMANDS，提交到本地 Git。

### 修改文件

- `backend/app/data_sources/sector/ths.py`（重写为字母分组列表解析）
- `backend/scripts/fetch_ths_sectors.py`、`backend/scripts/test_sector_sources.py`
- `backend/data/sectors.csv`（351 条）、`backend/data/data_sources.csv`
- `backend/README.md`、`README.md`、`docs/ARCHITECTURE.md`
- `docs/ai/TASKS.md`、`docs/ai/COMMANDS.md`、`docs/ai/tasks/TASK-005-ths-concept-category-list.md`

## 结果描述

- 爬虫现在只做一件事：从 `https://q.10jqka.com.cn/gn/` 首页抓取按 `A~E / F~J / K~O / P~T / U~Z / 数字` 分组的全部概念板块名称，共 351 个，代码与名称均无重复。
- 结果已保存到 `backend/data/sectors.csv`（351 条）并更新 `backend/data/data_sources.csv`；同花顺数据来源网页已写入后端使用说明文档。
- 本次改动与之前积压的本地提交均已成功推送到 GitHub `origin/main`。

## 遗留问题 / 后续建议

- 通达信、开盘啦/开盘红数据源仍为预留状态。
- 后续若需要板块行情或成分股，可另起任务在此清单基础上按需扩展。
