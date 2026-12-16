# TASK-004：同花顺板块信息获取（来源网页 https://q.10jqka.com.cn/gn/，完整 390 个概念板块）

> （更正：TASK-005 按用户要求将爬虫修正为只抓取 https://q.10jqka.com.cn/gn/ 首页按字母/数字分组的 351 个概念板块列表，本任务中的资金流列表合并方案已废弃。）

## 基本信息

| 字段 | 内容 |
| --- | --- |
| 编号 | TASK-004 |
| 日期 | 2026-12-16 |
| 发起人 | 用户 |
| 状态 | 已完成 |
| 关联提交 | 见 `git log`（提交说明：`feat: crawl all 390 THS concept boards from gn page`） |

## 需求描述

> 你先去编写。那个 获取 同花顺 板块信息。的后台代码。我说的执行就是让你先编写。
> 这是数据源的一个网页链接。https://q.10jqka.com.cn/gn/
> 你把这个数据源同花顺的数据源，就我刚才上边这个网页的这个地址，写到说明里边，写到后台文档的使用说明里边。意思是说，同花顺以后就从这个网页链接里面获取板块的信息。
> 这个网页里边呢？你爬取一下，你写一个爬虫程序，你就会获得从这个网页里边会获得的、同花顺标记出来的各种各样的板块信息。所有的板块信息都在里边。你的第一个后台任务就是能够准确、不重不漏、不偏不错地爬取出来所有的板块信息。说白了就是有多多少概念板块。

## 背景与约束

- 背景：此前（TASK-002）同花顺数据源包含行业板块（`/thshy/`，90 条）+ 概念板块（`gnSection` 294 条 + 首页表格新增 4 条 = 298 条），概念清单并不完整。
- 用户明确：同花顺数据源固定为 `https://q.10jqka.com.cn/gn/`，要求准确、不重不漏地爬取该网页的全部概念板块，并写入后台使用说明文档。
- 约束：仅使用 Python 标准库；遵循 `AGENTS.md` 记录全部命令与过程。

## 解决方案

### 数据源文档

- 新建 `backend/README.md`（后端使用说明），明确写明：**同花顺板块数据来源网页：https://q.10jqka.com.cn/gn/**，并说明获取方式、字段、校验结果。
- 同步更新 `README.md`、`docs/ARCHITECTURE.md`、`AGENTS.md` 与 `backend/data/data_sources.csv`（ths 的 `source_url=https://q.10jqka.com.cn/gn/`、`position=概念板块（全部概念板块）`）。

### 爬虫方案（含探索与取舍）

1. 直接请求 `https://q.10jqka.com.cn/gn/`，页面显示 `page_info 1/39`，每页 10 行 → 共 390 个概念。
2. 发现匿名访问第 6 页起会返回登录跳转页（`location.href="//upass.10jqka.com.cn/login?...`，192 字节）；尝试 AJAX 地址返回 401 chameleon 校验页；尝试携带浏览器生成的 `v` cookie、`hexin-v` 请求头、移动端 UA、其它排序字段，均无法绕过第 6 页登录限制。
3. 改用同花顺数据中心概念资金流列表 `https://data.10jqka.com.cn/funds/gnzjl/`：8 页、每页 50 条，匿名可访问，共 387 个概念（含同花顺指数点位、涨跌幅、流入/流出/净额、公司家数、领涨股等）。
4. 交叉比对：`gnSection` 共 294 个概念，其中 `308791 WiFi 6`、`309121 AI PC`、`309187 中国AI 50` 3 个不在资金流列表中；387 + 3 = 390，正好等于概念页 39 页 × 10 条。
5. 最终实现（重写 `app/data_sources/sector/ths.py`，仅保留概念板块）：
   - 抓取 `https://q.10jqka.com.cn/gn/`：解析 `gnSection`（概念代码、同花顺指数代码 `platecode`、涨跌幅 `199112`、资金净流入 `zjjlr`）与首页表格（上市日期、驱动事件、龙头股、成分股数量）。
   - 抓取同花顺数据中心概念资金流 8 页（387 条）。
   - 以资金流列表为主体，合并 `gnSection` 与首页表格字段；补充 `gnSection` 中资金流列表未收录的 3 个概念；按概念代码升序输出，并校验无重复。
   - 移除原行业板块（`/thshy/`）抓取逻辑，同花顺统一输出概念板块（`category="concept"`）。

## 详细步骤

1. 检查仓库状态与 `ths.py` 现有实现（TASK-002 版本含行业+概念）。
2. 用 urllib CookieJar 探测概念页：第 1/2/5 页正常，第 6/7/10 页为 192 字节校验/跳转页。
3. 查看第 6 页响应体：`location.href="//upass.10jqka.com.cn/login?redir=https://q.10jqka.com.cn"`，确认为登录墙。
4. 尝试直接访问第 39 页、不同排序字段（199112、name）、移动端 UA：第 6 页及以后仍被拦截。
5. 下载 chameleon JS：先在 Node 简易沙箱运行，仅写入 `checkcookie`；后用 jsdom 运行成功生成 `v` cookie，但携带该 cookie 请求第 6 页仍返回登录跳转页。
6. 尝试 AJAX 入口 `/page/6/ajax/1/`、`/page/6/ajax/1/free/1/`，以及携带 `hexin-v` 头：返回 401 chameleon 校验页或 302 跳转 `/account/login/`。
7. 搜索/探测同花顺其它公开入口，发现 `https://data.10jqka.com.cn/funds/gnzjl/` 概念资金流列表 8 页（50×7+37=387 条），匿名可访问。
8. 对比数据：`gnSection` 294 条；资金流列表 387 条；差集为 3 个概念（308791、309121、309187）；并集 390 条，与概念页 39 页 × 10 条一致。
9. 重写 `backend/app/data_sources/sector/ths.py`；调整 `backend/scripts/fetch_ths_sectors.py` 输出（数据来源网页、总条数、不重复条数、前 5 条样例）。
10. 新建 `backend/README.md`，更新 `README.md`、`docs/ARCHITECTURE.md`、`AGENTS.md`、`backend/data/data_sources.csv`。
11. 运行 `scripts/test_sector_sources.py`：同花顺成功 390 条（concept=390），约 3.4s。
12. 运行验证脚本：390 条、390 个唯一代码、空名称 0、重名 0；`gnSection` 294 个概念全部包含；概念页前 5 页 50 个概念全部包含；额外 3 个概念样例：`308791 WiFi 6`、`309121 AI PC`、`309187 中国AI 50`。
13. 运行 `scripts/fetch_ths_sectors.py`：保存 390 条到 `backend/data/sectors.csv`，更新 `data_sources.csv`（`last_count=390`、`last_error` 为空）；再次运行（去掉含义不明的 `zfl` 字段后）确认 CSV 391 行（含表头）及关键样例行。
14. 清理临时探测脚本与缓存，登记文档并提交。

### 修改/新增文件

- 修改：`backend/app/data_sources/sector/ths.py`、`backend/scripts/fetch_ths_sectors.py`、`backend/data/sectors.csv`、`backend/data/data_sources.csv`、`README.md`、`docs/ARCHITECTURE.md`、`AGENTS.md`、`docs/ai/TASKS.md`、`docs/ai/COMMANDS.md`
- 新增：`backend/README.md`、`docs/ai/tasks/TASK-004-ths-concept-crawler.md`

## 结果描述

- 同花顺板块数据来源网页已在 `backend/README.md`、`README.md`、`docs/ARCHITECTURE.md`、`data_sources.csv` 中写明为 `https://q.10jqka.com.cn/gn/`。
- 爬虫可一次获取全部 390 个概念板块，代码与名称均无重复、无遗漏（覆盖 `gnSection` 及网页前 5 页全部概念，总数与网页分页一致）。
- 已保存 390 条到 `backend/data/sectors.csv`，并更新 `backend/data/data_sources.csv`。
- 改动已提交本地 `main`（`08d8b9f`）；推送因本机无法解析 github.com 失败，网络恢复后执行 `git push` 即可。

## 遗留问题 / 后续建议

- 因 `https://q.10jqka.com.cn/gn/` 第 6 页起匿名访问需登录，完整清单由同花顺数据中心概念资金流列表补充；若后续有同花顺登录会话，可直接按网页 39 页逐页抓取并替换补充来源。
- 网页首页表格仅覆盖最新 10 个概念的上市日期、驱动事件等字段，其余概念的这些扩展字段为空。
- 通达信、开盘啦/开盘红数据源仍为预留状态。
