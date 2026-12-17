"""通达信概念板块成分股与全 A 股映射（免费、无需登录）。

数据来源同样是通达信行情服务器 TCP 协议：
1. ``block_gn.dat``：全部概念板块及其成分股代码（6 位数字）；
2. 证券列表接口（新版 stock_list 协议，支持北交所）：获取沪、深、北三个市场的
   证券代码与名称，按 A 股代码前缀筛选出全部 A 股：
   - 深圳（market=0）：000/001/002/003/300/301/302
   - 上海（market=1）：600/601/603/605/688/689
   - 北京（market=2）：920

将 ``block_gn.dat`` 的成分股代码与全 A 股名单对齐，得到：
- 概念 → 成分股（代码、名称、市场）；
- 股票 → 所属概念（全部 A 股，无概念时为空列表）。
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from app.data_sources.sector.tdx import (
    BLOCK_FILE,
    SOURCE_URL,
    TdxHqClient,
    parse_block_file,
)

MARKET_CODES = {0: "sz", 1: "sh", 2: "bj"}
MARKET_LABELS = {"sz": "深证", "sh": "上证", "bj": "北证"}

# 各市场的 A 股代码前缀（排除指数、基金、债券、B 股等）
A_SHARE_PREFIXES: dict[int, tuple[str, ...]] = {
    0: ("000", "001", "002", "003", "300", "301", "302"),
    1: ("600", "601", "603", "605", "688", "689"),
    2: ("920",),
}


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def fetch_a_share_stocks(
    client: TdxHqClient | None = None,
    *,
    timeout: float = 5.0,
    retries: int = 3,
) -> list[dict[str, str]]:
    """获取全部 A 股（上证、深证、创业、科创、北证）的代码、名称与市场。"""
    owns_client = client is None
    if client is None:
        client = TdxHqClient(timeout=timeout, retries=retries)
    try:
        stocks: list[dict[str, str]] = []
        seen: set[str] = set()
        for market, prefixes in A_SHARE_PREFIXES.items():
            total = client.get_security_count(market)
            start = 0
            while start < total:
                page = client.get_security_list(market, start, 1000)
                if not page:
                    break
                for item in page:
                    code = item["code"]
                    name = item["name"]
                    if not name or code in seen or not code.startswith(prefixes):
                        continue
                    seen.add(code)
                    stocks.append(
                        {"code": code, "name": name, "market": MARKET_CODES[market]}
                    )
                start += len(page)
        return stocks
    finally:
        if owns_client:
            client.close()


def fetch_tdx_concept_stock_mapping(
    *,
    timeout: float = 5.0,
    retries: int = 3,
    hosts: tuple[tuple[str, int], ...] | list[tuple[str, int]] | None = None,
) -> dict[str, Any]:
    """一次性获取通达信全部概念及全部 A 股与概念的映射关系。"""
    with TdxHqClient(hosts=hosts, timeout=timeout, retries=retries) as client:
        blocks = parse_block_file(client.get_block_file(BLOCK_FILE))
        if not blocks:
            raise RuntimeError("通达信概念板块文件解析失败：未找到任何板块")
        stocks = fetch_a_share_stocks(client)

    if not stocks:
        raise RuntimeError("通达信证券列表解析失败：未获取到任何 A 股")

    stock_by_code = {stock["code"]: stock for stock in stocks}
    stock_concepts: dict[str, list[str]] = {stock["code"]: [] for stock in stocks}

    concepts: list[dict[str, Any]] = []
    missing_codes: set[str] = set()
    total_links = 0
    for block in blocks:
        members: list[dict[str, str]] = []
        for code in block["codes"]:
            stock = stock_by_code.get(code)
            if stock is None:
                missing_codes.add(code)
                continue
            members.append(dict(stock))
            stock_concepts[code].append(block["name"])
        total_links += len(members)
        concepts.append(
            {
                "code": block["name"],
                "name": block["name"],
                "block_type": block["block_type"],
                "stock_count": len(members),
                "stocks": members,
            }
        )

    stock_entries: list[dict[str, Any]] = []
    for stock in stocks:
        names = stock_concepts[stock["code"]]
        stock_entries.append(
            {
                "code": stock["code"],
                "name": stock["name"],
                "market": stock["market"],
                "concept_count": len(names),
                "concepts": names,
            }
        )

    market_counts = {code: 0 for code in MARKET_CODES.values()}
    for stock in stocks:
        market_counts[stock["market"]] += 1

    return {
        "source": "tdx",
        "source_name": "通达信",
        "source_url": SOURCE_URL,
        "updated_at": now_iso(),
        "concept_count": len(concepts),
        "stock_count": len(stock_entries),
        "stock_with_concept_count": sum(
            1 for item in stock_entries if item["concept_count"] > 0
        ),
        "total_stock_links": total_links,
        "market_stock_counts": market_counts,
        "unmatched_code_count": len(missing_codes),
        "unmatched_codes": sorted(missing_codes),
        "concepts": concepts,
        "stocks": stock_entries,
    }
