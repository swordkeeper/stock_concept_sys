from __future__ import annotations

import html
import json
import re
import time
import urllib.request
from html.parser import HTMLParser
from typing import Any

from app.data_sources.sector.base import SectorDataSource, SectorInfo

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)

# 同花顺板块数据来源网页（概念板块列表，共 39 页）
SOURCE_URL = "https://q.10jqka.com.cn/gn/"
# 同花顺数据中心概念资金流列表：补充该网页第 6 页起需登录而无法匿名访问的完整概念清单
GN_LIST_PAGE_URL = "https://data.10jqka.com.cn/funds/gnzjl/"
GN_LIST_INDEX_URL = (
    "https://data.10jqka.com.cn/funds/gnzjl/field/tradezdf/order/desc/page/{page}/"
)

_PAGE_INFO_RE = re.compile(r'page_info">\s*\d+\s*/\s*(\d+)')
_CODE_RE = re.compile(r"/code/(\d+)/")
_STOCK_SYMBOL_RE = re.compile(r"/(\d{6})/")
_GN_SECTION_RE = re.compile(r'id="gnSection"\s+value=\'(.*?)\'', re.S)


def _http_get(url: str, referer: str, timeout: float) -> str:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Referer": referer,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        raw = response.read()
        charset = response.headers.get_content_charset() or "gbk"
    try:
        return raw.decode(charset)
    except (LookupError, UnicodeDecodeError):
        return raw.decode("gbk", errors="replace")


class _TableParser(HTMLParser):
    """解析 tbody 中的表格行，收集每个单元格的文本与首个链接。"""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[list[tuple[str, str | None]]] = []
        self._in_thead = False
        self._in_tbody = False
        self._in_tr = False
        self._in_td = False
        self._cells: list[tuple[str, str | None]] = []
        self._text: list[str] = []
        self._href: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "thead":
            self._in_thead = True
        elif tag == "tbody":
            self._in_tbody = True
        elif tag == "tr" and self._in_tbody and not self._in_thead:
            self._in_tr = True
            self._cells = []
        elif tag == "td" and self._in_tr:
            self._in_td = True
            self._text = []
            self._href = None
        elif tag == "a" and self._in_td and self._href is None:
            href = dict(attrs).get("href")
            if href:
                self._href = href

    def handle_endtag(self, tag: str) -> None:
        if tag == "thead":
            self._in_thead = False
        elif tag == "tbody":
            self._in_tbody = False
        elif tag == "td" and self._in_td:
            text = re.sub(r"\s+", " ", "".join(self._text)).strip()
            self._cells.append((text, self._href))
            self._in_td = False
        elif tag == "tr" and self._in_tr:
            if self._cells:
                self.rows.append(self._cells)
            self._in_tr = False

    def handle_data(self, data: str) -> None:
        if self._in_td:
            self._text.append(data)


def _parse_table_rows(page_html: str) -> list[list[tuple[str, str | None]]]:
    parser = _TableParser()
    parser.feed(page_html)
    parser.close()
    return parser.rows


def _total_pages(page_html: str) -> int:
    match = _PAGE_INFO_RE.search(page_html)
    if not match:
        return 1
    return max(1, int(match.group(1)))


def _to_float(text: str) -> float | None:
    value = (text or "").strip().replace(",", "").replace("%", "")
    if not value or value in {"--", "-"}:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _to_int(text: str) -> int | None:
    value = (text or "").strip().replace(",", "")
    if not value or value in {"--", "-"}:
        return None
    try:
        return int(float(value))
    except ValueError:
        return None


def _extract_code(href: str | None) -> str | None:
    if not href:
        return None
    match = _CODE_RE.search(href)
    return match.group(1) if match else None


def _extract_stock_symbol(href: str | None) -> str | None:
    if not href:
        return None
    match = _STOCK_SYMBOL_RE.search(href)
    return match.group(1) if match else None


def _is_challenge_page(page_html: str) -> bool:
    """识别同花顺 chameleon 反爬校验页或登录跳转页。"""
    if "<table" in page_html:
        return False
    return "chameleon" in page_html or "upass.10jqka.com.cn/login" in page_html


def _parse_gn_section(page_html: str) -> dict[str, dict[str, Any]]:
    """解析概念页内嵌的 gnSection 数据，按概念 cid 索引行情信息。"""
    match = _GN_SECTION_RE.search(page_html)
    if not match:
        return {}
    try:
        data = json.loads(html.unescape(match.group(1)))
    except json.JSONDecodeError:
        return {}
    if not isinstance(data, dict):
        return {}
    by_cid: dict[str, dict[str, Any]] = {}
    for entry in data.values():
        if isinstance(entry, dict) and entry.get("cid") is not None:
            by_cid[str(entry["cid"])] = entry
    return by_cid


def _parse_gn_table_details(
    rows: list[list[tuple[str, str | None]]],
) -> dict[str, dict[str, Any]]:
    """解析概念页表格行：日期、概念名称/代码、驱动事件、龙头股、成分股数量。"""
    details: dict[str, dict[str, Any]] = {}
    for cells in rows:
        if len(cells) < 5:
            continue
        code = _extract_code(cells[1][1])
        if not code:
            continue
        lead = cells[3][0]
        details[code] = {
            "listed_date": cells[0][0] or None,
            "driver_event": cells[2][0] or None,
            "lead_stock_name": lead if lead and lead != "--" else None,
            "constituent_count": _to_int(cells[4][0]),
        }
    return details


def _parse_fund_flow_rows(page_html: str) -> list[dict[str, Any]]:
    """解析概念资金流列表的一页（每页 50 条概念）。"""
    body = page_html.split("<tbody>", 1)[-1].split("</tbody>", 1)[0]
    items: list[dict[str, Any]] = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", body, re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
        if len(cells) < 11:
            continue
        name_match = re.search(
            r'/gn/detail/code/(\d+)/"[^>]*>([^<]+)<', cells[1]
        )
        if not name_match:
            continue
        code = name_match.group(1)
        name = name_match.group(2).strip()
        lead_cell = cells[8]
        lead_match = re.search(r'/(\d{6})/"[^>]*>([^<]+)<', lead_cell)
        items.append(
            {
                "code": code,
                "name": name,
                "index_value": _to_float(re.sub(r"<[^>]+>", "", cells[2])),
                "change_percent": _to_float(re.sub(r"<[^>]+>", "", cells[3])),
                "inflow": _to_float(re.sub(r"<[^>]+>", "", cells[4])),
                "outflow": _to_float(re.sub(r"<[^>]+>", "", cells[5])),
                "net_inflow": _to_float(re.sub(r"<[^>]+>", "", cells[6])),
                "constituent_count": _to_int(re.sub(r"<[^>]+>", "", cells[7])),
                "lead_stock_name": lead_match.group(2).strip() if lead_match else None,
                "lead_stock_symbol": lead_match.group(1) if lead_match else None,
                "lead_stock_change_percent": _to_float(
                    re.sub(r"<[^>]+>", "", cells[9])
                ),
                "lead_stock_price": _to_float(re.sub(r"<[^>]+>", "", cells[10])),
            }
        )
    return items


class ThsSectorDataSource(SectorDataSource):
    """同花顺板块数据源：从 https://q.10jqka.com.cn/gn/ 获取全部概念板块。"""

    source_id = "ths"
    source_name = "同花顺"
    implemented = True
    source_url = SOURCE_URL
    source_urls = [SOURCE_URL, GN_LIST_PAGE_URL]

    def __init__(self, timeout: float = 15.0, page_interval: float = 0.3) -> None:
        self.timeout = timeout
        self.page_interval = page_interval

    def fetch_sectors(self) -> list[SectorInfo]:
        home_html = _http_get(SOURCE_URL, SOURCE_URL, self.timeout)
        if _is_challenge_page(home_html):
            raise RuntimeError("同花顺概念页触发反爬校验或登录跳转")

        gn_section = _parse_gn_section(home_html)
        if not gn_section:
            raise RuntimeError("同花顺概念页解析失败：未找到 gnSection 数据")
        home_details = _parse_gn_table_details(_parse_table_rows(home_html))

        flow_rows = self._fetch_fund_flow_rows()

        items: dict[str, SectorInfo] = {}
        for row in flow_rows:
            code = row["code"]
            quote = gn_section.get(code, {})
            extra: dict[str, Any] = {}
            quote_code = quote.get("platecode")
            if quote_code:
                extra["quote_code"] = str(quote_code)
            if row["index_value"] is not None:
                extra["index_value"] = row["index_value"]
            if row["inflow"] is not None:
                extra["inflow"] = row["inflow"]
            if row["outflow"] is not None:
                extra["outflow"] = row["outflow"]
            detail = home_details.get(code)
            if detail:
                for key, value in detail.items():
                    if value is not None:
                        extra[key] = value
            items[code] = SectorInfo(
                source="ths",
                code=code,
                name=row["name"],
                category="concept",
                change_percent=row["change_percent"],
                net_inflow=row["net_inflow"],
                constituent_count=row["constituent_count"],
                lead_stock_name=row["lead_stock_name"],
                lead_stock_symbol=row["lead_stock_symbol"],
                lead_stock_price=row["lead_stock_price"],
                lead_stock_change_percent=row["lead_stock_change_percent"],
                extra=extra,
            )

        # 补充 gnSection 中存在但资金流列表未收录的概念，保证不遗漏
        for code, quote in gn_section.items():
            if code in items:
                continue
            name = str(quote.get("platename") or "").strip()
            if not name:
                continue
            extra = {"quote_code": str(quote.get("platecode") or "")}
            detail = home_details.get(code) or {}
            for key, value in detail.items():
                if value is not None:
                    extra[key] = value
            items[code] = SectorInfo(
                source="ths",
                code=code,
                name=name,
                category="concept",
                change_percent=_to_float(str(quote.get("199112", ""))),
                net_inflow=_to_float(str(quote.get("zjjlr", ""))),
                constituent_count=detail.get("constituent_count"),
                lead_stock_name=detail.get("lead_stock_name"),
                extra=extra,
            )

        return [items[code] for code in sorted(items, key=int)]

    def _fetch_fund_flow_rows(self) -> list[dict[str, Any]]:
        first_html = _http_get(GN_LIST_PAGE_URL, GN_LIST_PAGE_URL, self.timeout)
        if _is_challenge_page(first_html):
            raise RuntimeError("同花顺概念列表触发反爬校验或登录跳转")
        total_pages = _total_pages(first_html)
        rows = _parse_fund_flow_rows(first_html)
        for page in range(2, total_pages + 1):
            time.sleep(self.page_interval)
            page_html = _http_get(
                GN_LIST_INDEX_URL.format(page=page), GN_LIST_PAGE_URL, self.timeout
            )
            if _is_challenge_page(page_html):
                raise RuntimeError(f"同花顺概念列表第 {page} 页触发反爬校验或登录跳转")
            rows.extend(_parse_fund_flow_rows(page_html))
        return rows
