"""同花顺概念板块成分股获取。

从 https://q.10jqka.com.cn/gn/detail/code/{概念代码}/ 进入概念详情页，
翻页抓取该概念下的全部股票，只保留股票代码和名称。

注意：同花顺匿名访问概念详情页只开放前 5 页（50 只股票），
第 6 页起会跳转到登录页。若在环境变量 THS_COOKIE 中提供已登录的 Cookie，
程序会携带该 Cookie 继续抓取后面的页。
"""

from __future__ import annotations

import html as html_lib
import os
import re
import time
import urllib.request
from dataclasses import dataclass, field

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)

DETAIL_URL = "https://q.10jqka.com.cn/gn/detail/code/{code}/"
PAGE_URL = "https://q.10jqka.com.cn/gn/detail/code/{code}/page/{page}/"

_TABLE_MARKER = '<table class="m-table m-pager-table"'
_PAGE_INFO_RE = re.compile(r'page_info">\s*(\d+)\s*/\s*(\d+)')
_CODE_RE = re.compile(r"^\d{6}$")


class ThsLoginRequired(RuntimeError):
    """同花顺第 6 页起需要登录时抛出。"""


@dataclass
class ConceptStock:
    code: str
    name: str


@dataclass
class ConceptStocksResult:
    code: str
    name: str
    total_pages: int = 0
    fetched_pages: int = 0
    complete: bool = False
    stocks: list[ConceptStock] = field(default_factory=list)
    error: str = ""

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "name": self.name,
            "total_pages": self.total_pages,
            "fetched_pages": self.fetched_pages,
            "complete": self.complete,
            "error": self.error,
            "stock_count": len(self.stocks),
            "stocks": [{"code": item.code, "name": item.name} for item in self.stocks],
        }


def _http_get(url: str, referer: str, timeout: float, cookie: str | None = None) -> str:
    headers = {
        "User-Agent": USER_AGENT,
        "Referer": referer,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9",
    }
    if cookie:
        headers["Cookie"] = cookie
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        raw = response.read()
    return raw.decode("gbk", errors="replace")


def _is_login_page(page_html: str) -> bool:
    return _TABLE_MARKER not in page_html


def parse_page_info(page_html: str) -> tuple[int, int] | None:
    match = _PAGE_INFO_RE.search(page_html)
    if not match:
        return None
    return int(match.group(1)), int(match.group(2))


def parse_stock_table(page_html: str) -> list[ConceptStock]:
    """解析概念详情页主表格，只取股票代码和名称两列。"""
    if _TABLE_MARKER not in page_html:
        return []
    part = page_html.split(_TABLE_MARKER, 1)[1].split("</table>", 1)[0]
    body = part.split("<tbody>", 1)[-1].split("</tbody>", 1)[0]
    stocks: list[ConceptStock] = []
    for row_html in re.findall(r"<tr[^>]*>(.*?)</tr>", body, re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row_html, re.S)
        if len(cells) < 3:
            continue
        code = html_lib.unescape(re.sub(r"<[^>]+>", "", cells[1])).strip()
        name = html_lib.unescape(re.sub(r"<[^>]+>", "", cells[2])).strip()
        if _CODE_RE.match(code) and name:
            stocks.append(ConceptStock(code=code, name=name))
    return stocks


def fetch_concept_stocks(
    concept_code: str,
    concept_name: str,
    *,
    timeout: float = 15.0,
    interval: float = 0.15,
    cookie: str | None = None,
    max_pages: int | None = None,
    progress: object | None = None,
) -> ConceptStocksResult:
    """抓取单个概念下所有页的股票代码和名称。"""
    result = ConceptStocksResult(code=concept_code, name=concept_name)
    referer = DETAIL_URL.format(code=concept_code)
    seen: set[str] = set()
    effective_cookie = cookie if cookie is not None else os.environ.get("THS_COOKIE")

    page = 1
    while True:
        if max_pages is not None and page > max_pages:
            break
        url = referer if page == 1 else PAGE_URL.format(code=concept_code, page=page)
        try:
            page_html = _http_get(url, referer, timeout, effective_cookie)
        except Exception as exc:  # noqa: BLE001 - 记录到结果并返回已抓取部分
            result.error = f"第 {page} 页请求失败: {type(exc).__name__}: {exc}"
            break
        if _is_login_page(page_html):
            result.error = f"第 {page} 页起需要登录同花顺（匿名仅可查看前 5 页）"
            break
        if page == 1:
            info = parse_page_info(page_html)
            result.total_pages = info[1] if info else 1
        rows = parse_stock_table(page_html)
        if not rows:
            result.error = f"第 {page} 页未解析到股票数据"
            break
        for row in rows:
            if row.code not in seen:
                seen.add(row.code)
                result.stocks.append(row)
        result.fetched_pages = page
        if progress is not None and callable(progress):
            progress(page, result.total_pages or 1, len(result.stocks))
        if page >= (result.total_pages or 1):
            break
        page += 1
        if interval > 0:
            time.sleep(interval)

    result.complete = (
        not result.error
        and result.total_pages > 0
        and result.fetched_pages >= result.total_pages
        and (max_pages is None or max_pages >= result.total_pages)
    )
    return result
