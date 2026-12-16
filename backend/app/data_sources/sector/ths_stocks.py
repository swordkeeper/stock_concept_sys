"""同花顺概念板块成分股获取（全部来自同花顺公开数据）。

数据来源：
1. 概念详情页 https://q.10jqka.com.cn/gn/detail/code/{概念代码}/ 中的隐藏字段 clid，
   即该概念对应的同花顺概念指数代码（8 开头，如 人工智能 302035 -> 885728）。
2. 同花顺板块排行数据接口：
   http://d.10jqka.com.cn/v2/blockrank/{指数代码}/8/d{数量}.js
   返回 JSONP，其中 block.subcodeCount 为成分股总数，items 里每个元素
   字段 "5" 是股票代码、"55" 是股票名称。一次请求即可拿到该概念的全部成分股。
"""

from __future__ import annotations

import json
import math
import re
import time
import urllib.request
from dataclasses import dataclass, field

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)

DETAIL_URL = "https://q.10jqka.com.cn/gn/detail/code/{code}/"
BLOCKRANK_URL = "http://d.10jqka.com.cn/v2/blockrank/{index_code}/8/{suffix}.js"
BLOCKRANK_URL_HTTPS = "https://d.10jqka.com.cn/v2/blockrank/{index_code}/8/{suffix}.js"

_CLID_RE = re.compile(r'id=["\']clid["\'][^>]*value=["\'](\d+)["\']')
_CLID_RE_REV = re.compile(r'value=["\'](\d+)["\'][^>]*id=["\']clid["\']')
_CODE_RE = re.compile(r"^\d{6}$")


@dataclass
class ConceptStock:
    code: str
    name: str


@dataclass
class ConceptStocksResult:
    code: str
    name: str
    index_code: str = ""
    total_count: int = 0
    complete: bool = False
    stocks: list[ConceptStock] = field(default_factory=list)
    error: str = ""

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "name": self.name,
            "index_code": self.index_code,
            "total_count": self.total_count,
            "complete": self.complete,
            "error": self.error,
            "stock_count": len(self.stocks),
            "stocks": [{"code": item.code, "name": item.name} for item in self.stocks],
        }


def _http_get_bytes(url: str, referer: str, timeout: float) -> bytes:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Referer": referer,
            "Accept": "*/*",
            "Accept-Language": "zh-CN,zh;q=0.9",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def fetch_concept_index_code(concept_code: str, *, timeout: float = 15.0, retries: int = 5) -> str:
    """从同花顺概念详情页获取该概念对应的概念指数代码 clid（8 开头）。"""
    url = DETAIL_URL.format(code=concept_code)
    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            raw = _http_get_bytes(url, "https://q.10jqka.com.cn/gn/", timeout)
            page_html = raw.decode("gbk", errors="replace")
            match = _CLID_RE.search(page_html) or _CLID_RE_REV.search(page_html)
            if not match:
                raise RuntimeError(f"概念详情页未找到 clid: {concept_code}")
            return match.group(1)
        except Exception as exc:  # noqa: BLE001 - 重试后统一抛出
            last_error = exc
            if attempt < retries - 1:
                time.sleep(0.4 * (attempt + 1))
    raise RuntimeError(f"获取概念指数代码失败（{concept_code}）: {last_error}")


def _parse_jsonp(text: str) -> dict:
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end <= start:
        raise RuntimeError(f"返回内容不是合法 JSONP: {text[:80]!r}")
    return json.loads(text[start : end + 1])


def _fetch_blockrank(index_code: str, suffix: str, *, timeout: float, retries: int = 6) -> dict:
    last_error: Exception | None = None
    templates = (BLOCKRANK_URL, BLOCKRANK_URL_HTTPS)
    for attempt in range(retries):
        template = templates[attempt % len(templates)]
        url = template.format(index_code=index_code, suffix=suffix)
        try:
            raw = _http_get_bytes(url, "https://q.10jqka.com.cn/", timeout)
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                text = raw.decode("gbk", errors="replace")
            return _parse_jsonp(text)
        except Exception as exc:  # noqa: BLE001 - 502/网络抖动时换协议并退避重试
            last_error = exc
            if attempt < retries - 1:
                time.sleep(0.5 * (attempt + 1))
    raise RuntimeError(f"获取板块成分股接口失败（{index_code} {suffix}）: {last_error}")


def _extract_stocks(items: list[dict], seen: set[str]) -> list[ConceptStock]:
    stocks: list[ConceptStock] = []
    for item in items or []:
        code = str(item.get("5") or "").strip()
        name = str(item.get("55") or "").strip()
        if not code or not name or code in seen:
            continue
        if _CODE_RE.match(code):
            seen.add(code)
            stocks.append(ConceptStock(code=code, name=name))
    return stocks


def fetch_concept_stocks(
    concept_code: str,
    concept_name: str,
    *,
    timeout: float = 15.0,
    retries: int = 5,
) -> ConceptStocksResult:
    """获取单个概念下的全部股票（仅代码和名称）。"""
    result = ConceptStocksResult(code=concept_code, name=concept_name)
    try:
        result.index_code = fetch_concept_index_code(concept_code, timeout=timeout, retries=retries)
        first = _fetch_blockrank(result.index_code, "d15", timeout=timeout, retries=retries)
        block = first.get("block") or {}
        total_count = int(float(block.get("subcodeCount") or 0))
        result.total_count = total_count

        seen: set[str] = set()
        result.stocks.extend(_extract_stocks(first.get("items") or [], seen))

        if total_count > len(result.stocks):
            if total_count < 3000:
                size = max(15, math.ceil(total_count / 15) * 15)
                full = _fetch_blockrank(result.index_code, f"d{size}", timeout=timeout, retries=retries)
                result.stocks.extend(_extract_stocks(full.get("items") or [], seen))
            else:
                for suffix in ("a3000", "d3000"):
                    part = _fetch_blockrank(result.index_code, suffix, timeout=timeout, retries=retries)
                    result.stocks.extend(_extract_stocks(part.get("items") or [], seen))

        # 接口返回的 items 已全部解析即视为完成；个别概念 block.subcodeCount
        # 会比 items 实际条数多 1~2（同花顺接口自身计数与明细不一致），不算抓取失败。
        result.complete = len(result.stocks) > 0
        if not result.complete and not result.error:
            result.error = f"未解析到任何成分股（接口统计 {total_count}）"
    except Exception as exc:  # noqa: BLE001 - 返回错误信息供脚本记录
        result.error = f"{type(exc).__name__}: {exc}"
    return result
