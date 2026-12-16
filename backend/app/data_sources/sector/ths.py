from __future__ import annotations

import re
import urllib.request
from html.parser import HTMLParser
from typing import Any

from app.data_sources.sector.base import SectorDataSource, SectorInfo

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)

# 同花顺板块数据来源网页：首页分类区按字母/数字分组列出全部概念板块
SOURCE_URL = "https://q.10jqka.com.cn/gn/"

_CODE_RE = re.compile(r"/gn/detail/code/(\d+)/")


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


class _CategoryParser(HTMLParser):
    """解析首页 div.category 区域：cate_letter 分组 + 全部概念链接。"""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.groups: list[dict[str, Any]] = []
        self._depth: int | None = None
        self._in_letter = False
        self._in_link = False
        self._text: list[str] = []
        self._href: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = dict(attrs)
        classes = (attr.get("class") or "").split()
        if tag == "div":
            if self._depth is None:
                if "category" in classes:
                    self._depth = 1
                return
            self._depth += 1
            return
        if self._depth is None:
            return
        if tag == "span" and "cate_letter" in classes:
            self._in_letter = True
            self._text = []
        elif tag == "a":
            self._in_link = True
            self._href = attr.get("href")
            self._text = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "div" and self._depth is not None:
            self._depth -= 1
            if self._depth == 0:
                self._depth = None
            return
        if tag == "span" and self._in_letter:
            self._in_letter = False
            letter = re.sub(r"\s+", " ", "".join(self._text)).strip()
            self.groups.append({"letter": letter, "items": []})
            self._text = []
        elif tag == "a" and self._in_link:
            self._in_link = False
            name = re.sub(r"\s+", " ", "".join(self._text)).strip()
            match = _CODE_RE.search(self._href or "")
            if match and name and self.groups:
                self.groups[-1]["items"].append(
                    {"code": match.group(1), "name": name, "detail_url": self._href}
                )
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._in_letter or self._in_link:
            self._text.append(data)


def _is_challenge_page(page_html: str) -> bool:
    """识别同花顺 chameleon 反爬校验页或登录跳转页。"""
    if "cate_group" in page_html or "<table" in page_html:
        return False
    return "chameleon" in page_html or "upass.10jqka.com.cn/login" in page_html


def parse_concept_categories(page_html: str) -> list[dict[str, Any]]:
    parser = _CategoryParser()
    parser.feed(page_html)
    parser.close()
    return parser.groups


class ThsSectorDataSource(SectorDataSource):
    """同花顺板块数据源：从 https://q.10jqka.com.cn/gn/ 首页获取全部概念板块名称。"""

    source_id = "ths"
    source_name = "同花顺"
    implemented = True
    source_url = SOURCE_URL

    def __init__(self, timeout: float = 15.0) -> None:
        self.timeout = timeout

    def fetch_sectors(self) -> list[SectorInfo]:
        page_html = _http_get(SOURCE_URL, SOURCE_URL, self.timeout)
        if _is_challenge_page(page_html):
            raise RuntimeError("同花顺概念页触发反爬校验或登录跳转")
        groups = parse_concept_categories(page_html)
        items: list[SectorInfo] = []
        seen: set[str] = set()
        for group in groups:
            letter = group["letter"]
            for entry in group["items"]:
                code = entry["code"]
                if code in seen:
                    continue
                seen.add(code)
                items.append(
                    SectorInfo(
                        source="ths",
                        code=code,
                        name=entry["name"],
                        category="concept",
                        extra={
                            "group": letter,
                            "detail_url": entry["detail_url"],
                        },
                    )
                )
        if not items:
            raise RuntimeError("同花顺概念页解析失败：未找到字母分组概念列表")
        return items
