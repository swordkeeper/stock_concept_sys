# TASK-007：补充记录同花顺“全部概念获取”与“概念成分股获取”方法细节

## 基本信息

| 字段 | 内容 |
| --- | --- |
| 编号 | TASK-007 |
| 日期 | 2026-12-17 |
| 发起人 | 用户 |
| 状态 | 已完成 |

## 需求描述

> 你把之前获取所有同花顺概念的方法和细节。以及现在你说的这段，通过同花顺概念，获取所有概念包含的个股的细节，都记录如相应的文档。

## 完成内容

1. 在 [backend/README.md](../../../backend/README.md) 中完整记录两套方法：
   - **同花顺概念板块列表获取**：来源网页 `https://q.10jqka.com.cn/gn/`、请求头/GBK 编码、`div.category / div.cate_group / span.cate_letter / div.cate_items / a[href=/gn/detail/code/{code}/]` 的 HTML 结构、`_CategoryParser` 解析规则、去重与异常校验、分组数量 58+81+35+79+95+3=351、写入 `data/sectors.csv` 和 `data/data_sources.csv` 的字段及复现命令。
   - **同花顺概念成分股获取**：为什么不使用详情页逐页翻页（匿名仅前 5 页，第 6 页起跳转登录页）；从详情页隐藏字段 `id="clid"` 取概念指数代码；调用 `http://d.10jqka.com.cn/v2/blockrank/{index_code}/8/d15.js` 取 `block.subcodeCount` 与概念名称，再按 `ceil(总数/15)*15` 请求 `d{数量}.js` 一次拿全（≥3000 时合并 `a3000.js` + `d3000.js`）；JSONP 解析；字段 `"5"`=股票代码、`"55"`=股票名称；过滤/去重/完成判定；502 重试与 HTTP/HTTPS 交替、退避；并发、原子写入和 `--retry-incomplete`；输出 JSON 顶层与概念级字段；当前结果 351 概念、64753 条关系、全部 complete、5 个概念接口计数差异说明与示例（人工智能 1088 只、BC电池 52 只）。
2. 在 [docs/ARCHITECTURE.md](../../ARCHITECTURE.md) 实现要点中同步整理两套方法的关键步骤并指向 `backend/README.md` 详细章节。
3. 在 TASK-005、TASK-006 记录中加上指向 `backend/README.md` 对应详细章节的补充说明。
4. 本次记录登记到 `TASKS.md`、`COMMANDS.md`。

## 涉及文件

- `backend/README.md`
- `docs/ARCHITECTURE.md`
- `docs/ai/tasks/TASK-005-ths-concept-category-list.md`
- `docs/ai/tasks/TASK-006-ths-concept-stocks.md`
- `docs/ai/tasks/TASK-007-document-ths-methods.md`
- `docs/ai/TASKS.md`、`docs/ai/COMMANDS.md`

## 结果

文档补充完成，未改动运行时爬虫代码与数据文件。
