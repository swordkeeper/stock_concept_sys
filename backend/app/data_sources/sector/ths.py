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
BASE_URL = "https://q.10jqka.com.cn"
INDUSTRY_PAGE_URL = f"{BASE_URL}/thshy/"
INDUSTRY_INDEX_URL = f"{BASE_URL}/thshy/index/field/199112/order/desc/page/{{page}}/"
CONCEPT_PAGE_URL = f"{BASE_URL}/gn/"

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
    value = (text or "").strip().replace(",", "")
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


def _parse_industry_rows(rows: list[list[tuple[str, str | None]]]) -> list[SectorInfo]:
    items: list[SectorInfo] = []
    for cells in rows:
        if len(cells) < 12:
            continue
        name, href = cells[1]
        code = _extract_code(href)
        if not name or not code:
            continue
        lead_name, lead_href = cells[9]
        items.append(
            SectorInfo(
                source="ths",
                code=code,
                name=name,
                category="industry",
                change_percent=_to_float(cells[2][0]),
                total_volume=_to_float(cells[3][0]),
                total_amount=_to_float(cells[4][0]),
                net_inflow=_to_float(cells[5][0]),
                up_count=_to_int(cells[6][0]),
                down_count=_to_int(cells[7][0]),
                avg_price=_to_float(cells[8][0]),
                lead_stock_name=lead_name if lead_name and lead_name != "--" else None,
                lead_stock_symbol=_extract_stock_symbol(lead_href),
                lead_stock_price=_to_float(cells[10][0]),
                lead_stock_change_percent=_to_float(cells[11][0]),
            )
        )
    return items


def _is_challenge_page(page_html: str) -> bool:
    """识别同花顺 chameleon 反爬校验页（HTTP 200 但只有一段 JS 跳转）。"""
    return "chameleon" in page_html and "<table" not in page_html


def _parse_gn_section(page_html: str) -> dict[str, dict[str, Any]]:
    """解析页面内嵌的 gnSection 数据，按概念 cid 索引行情信息。"""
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


def _parse_concept_rows(
    rows: list[list[tuple[str, str | None]]],
    gn_section: dict[str, dict[str, Any]],
) -> list[SectorInfo]:
    items: list[SectorInfo] = []
    for cells in rows:
        if len(cells) < 5:
            continue
        name, href = cells[1]
        code = _extract_code(href)
        if not name or not code:
            continue
        quote = gn_section.get(code, {})
        extra: dict[str, Any] = {
            "listed_date": cells[0][0] or None,
            "driver_event": cells[2][0] or None,
        }
        quote_code = quote.get("platecode")
        if quote_code:
            extra["quote_code"] = str(quote_code)
        lead = cells[3][0]
        items.append(
            SectorInfo(
                source="ths",
                code=code,
                name=name,
                category="concept",
                change_percent=_to_float(str(quote.get("199112", ""))),
                net_inflow=_to_float(str(quote.get("zjjlr", ""))),
                constituent_count=_to_int(cells[4][0]),
                lead_stock_name=lead if lead and lead != "--" else None,
                extra=extra,
            )
        )
    return items


class ThsSectorDataSource(SectorDataSource):
    """同花顺板块数据源：抓取行业板块与概念板块列表。"""

    source_id = "ths"
    source_name = "同花顺"
    implemented = True

    def __init__(self, timeout: float = 15.0, page_interval: float = 0.3) -> None:
        self.timeout = timeout
        self.page_interval = page_interval

    def fetch_sectors(self) -> list[SectorInfo]:
        return self._fetch_industries() + self._fetch_concepts()

    def _fetch_pages(self, first_url: str, index_url: str, referer: str) -> list[str]:
        first_html = _http_get(first_url, referer, self.timeout)
        if _is_challenge_page(first_html):
            raise RuntimeError("同花顺触发反爬校验页（chameleon）")
        pages = _total_pages(first_html)
        html_pages = [first_html]
        for page in range(2, pages + 1):
            time.sleep(self.page_interval)
            page_html = _http_get(index_url.format(page=page), referer, self.timeout)
            if _is_challenge_page(page_html):
                raise RuntimeError(f"同花顺第 {page} 页触发反爬校验页（chameleon）")
            html_pages.append(page_html)
        return html_pages

    def _fetch_industries(self) -> list[SectorInfo]:
        pages = self._fetch_pages(INDUSTRY_PAGE_URL, INDUSTRY_INDEX_URL, INDUSTRY_PAGE_URL)
        items: list[SectorInfo] = []
        for page_html in pages:
            items.extend(_parse_industry_rows(_parse_table_rows(page_html)))
        return items

    def _fetch_concepts(self) -> list[SectorInfo]:
        # 概念页内嵌的 gnSection 包含全部概念板块及行情，第一页即完整；
        # 表格首行另提供上市日期、驱动事件、成分股数量等补充信息。
        page_html = _http_get(CONCEPT_PAGE_URL, CONCEPT_PAGE_URL, self.timeout)
        if _is_challenge_page(page_html):
            raise RuntimeError("同花顺触发反爬校验页（chameleon）")
        section = _parse_gn_section(page_html)
        if not section:
            raise RuntimeError("同花顺概念板块解析失败：未找到 gnSection 数据")

        details: dict[str, list[tuple[str, str | None]]] = {}
        for cells in _parse_table_rows(page_html):
            if len(cells) < 5:
                continue
            code = _extract_code(cells[1][1])
            if code:
                details[code] = cells

        items: list[SectorInfo] = []
        for cid, entry in section.items():
            code = str(cid)
            name = str(entry.get("platename") or "").strip()
            if not name:
                continue
            extra: dict[str, Any] = {"quote_code": str(entry.get("platecode") or "")}
            if entry.get("zfl") is not None:
                extra["zfl"] = entry["zfl"]
            cells = details.get(code)
            constituent_count = None
            lead_name = None
            if cells is not None:
                if cells[0][0]:
                    extra["listed_date"] = cells[0][0]
                if cells[2][0]:
                    extra["driver_event"] = cells[2][0]
                lead = cells[3][0]
                lead_name = lead if lead and lead != "--" else None
                constituent_count = _to_int(cells[4][0])
            items.append(
                SectorInfo(
                    source="ths",
                    code=code,
                    name=name,
                    category="concept",
                    change_percent=_to_float(str(entry.get("199112", ""))),
                    net_inflow=_to_float(str(entry.get("zjjlr", ""))),
                    constituent_count=constituent_count,
                    lead_stock_name=lead_name,
                    extra=extra,
                )
            )

        seen = {item.code for item in items}
        for code, cells in details.items():
            if code in seen:
                continue
            for item in _parse_concept_rows([cells], {}):
                if item.code not in seen:
                    items.append(item)
                    seen.add(item.code)
        return items
