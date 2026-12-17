"""开盘啦/开盘红概念板块与全部 A 股概念归属（免费、无需登录）。

数据来源为开盘啦 App 的公开 HTTP 接口（仅使用 Python 标准库，无需 Token）：

1. 全部 A 股清单：``GetInterviewsByDateStock``（c=StockLineData，Type=2），
   按交易日分页返回全市场个股的代码与名称；
2. 个股所属概念：``GetConceptJXBKw23``（c=StockF10Basic，域名 apparticle），
   返回该股票在开盘啦 App 中的全部概念/板块标签（CCode 如 801159、CName 如 机器人概念）。

将全部 A 股逐个查询后反向聚合，得到：
- 概念 → 成分股（代码、名称、市场）；
- 股票 → 所属概念（全部 A 股，无概念时为空列表）。

请求必须使用 Dalvik User-Agent，且参数中需带 ``apiv=w47``、``VerSion=6.2.20.2``；
概念标签代码为开盘啦自有板块代码（801xxx / 803xxx）。
"""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from typing import Any

from app.data_sources.sector.base import SectorDataSource, SectorInfo

API_HOST = "https://apparticle.longhuvip.com/w1/api/index.php"
STOCK_LIST_HOST = "https://apphwshhq.longhuvip.com/w1/api/index.php"
SOURCE_URL = f"{API_HOST}?a=GetConceptJXBKw23&c=StockF10Basic"
USER_AGENT = "Dalvik/2.1.0 (Linux; U; Android 12; ALN-AL00 Build/W528JS)"
DEVICE_ID = "05d1eb26d5461232fca4aae26ec4d88a7d3735dc"
APP_VERSION = "6.2.20.2"
API_VERSION = "w47"

# 各市场的 A 股代码前缀（与项目内其他数据源保持一致）
A_SHARE_PREFIXES: dict[str, tuple[str, ...]] = {
    "sz": ("000", "001", "002", "003", "300", "301", "302"),
    "sh": ("600", "601", "603", "605", "688", "689"),
    "bj": ("920",),
}
MARKET_LABELS = {"sz": "深证", "sh": "上证", "bj": "北证"}


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _post_json(
    url: str,
    params: dict[str, str],
    *,
    timeout: float = 10.0,
    retries: int = 3,
) -> dict[str, Any]:
    """向开盘啦接口发送 urlencoded POST 请求并解析 JSON（失败自动重试）。"""
    body = urllib.parse.urlencode(params).encode("utf-8")
    last_error: Exception | None = None
    for attempt in range(max(1, retries)):
        try:
            request = urllib.request.Request(
                url,
                data=body,
                headers={
                    "User-Agent": USER_AGENT,
                    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                },
            )
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read())
        except Exception as exc:  # noqa: BLE001 - 网络异常统一重试
            last_error = exc
            time.sleep(0.3 * (attempt + 1))
    raise RuntimeError(f"开盘啦接口请求失败: {url} ({last_error})")


def _market_of(code: str) -> str | None:
    for market, prefixes in A_SHARE_PREFIXES.items():
        if code.startswith(prefixes):
            return market
    return None


def fetch_kaipanla_stock_universe(
    *,
    trade_date: str | None = None,
    timeout: float = 10.0,
    retries: int = 3,
) -> tuple[list[dict[str, str]], str]:
    """获取开盘啦全市场 A 股清单（代码、名称、市场），返回 (stocks, 使用的交易日)。"""
    candidates: list[str] = []
    if trade_date:
        candidates = [trade_date]
    else:
        today = date.today()
        candidates = [(today - timedelta(days=i)).isoformat() for i in range(10)]

    for day in candidates:
        rows: list[list[Any]] = []
        total = 0
        index = 0
        while True:
            data = _post_json(
                STOCK_LIST_HOST,
                {
                    "Order": "1",
                    "a": "GetInterviewsByDateStock",
                    "st": "1000",
                    "c": "StockLineData",
                    "PhoneOSNew": "1",
                    "DeviceID": DEVICE_ID,
                    "VerSion": "5.23.0.4",
                    "DEnd": day,
                    "Index": str(index),
                    "DStart": day,
                    "apiv": "w44",
                    "Type": "2",
                    "Token": "0",
                    "UserID": "0",
                },
                timeout=timeout,
                retries=retries,
            )
            total = int(data.get("Count") or 0)
            page = data.get("List") or []
            if not page:
                break
            rows.extend(page)
            index += len(page)
            if index >= total:
                break
        if not rows:
            continue

        stocks: list[dict[str, str]] = []
        seen: set[str] = set()
        for row in rows:
            code = str(row[0]).strip()
            name = str(row[1]).strip()
            market = _market_of(code)
            if not code or not name or market is None or code in seen:
                continue
            seen.add(code)
            stocks.append({"code": code, "name": name, "market": market})
        if stocks:
            return stocks, day
    raise RuntimeError("开盘啦全市场股票清单获取失败：未获取到任何 A 股")


def fetch_stock_concepts(
    stock_id: str,
    *,
    timeout: float = 10.0,
    retries: int = 3,
) -> list[dict[str, str]]:
    """获取单只股票在开盘啦 App 中的全部概念/板块标签。"""
    data = _post_json(
        API_HOST,
        {
            "a": "GetConceptJXBKw23",
            "c": "StockF10Basic",
            "PhoneOSNew": "1",
            "DeviceID": DEVICE_ID,
            "VerSion": APP_VERSION,
            "Red": "0",
            "apiv": API_VERSION,
            "StockID": stock_id,
        },
        timeout=timeout,
        retries=retries,
    )
    if "List" not in data:
        raise RuntimeError(
            f"开盘啦个股概念接口返回异常({stock_id}): {data.get('errmsg') or data}"
        )
    items: list[dict[str, str]] = []
    for item in data.get("List") or []:
        code = str(item.get("CCode") or "").strip()
        name = str(item.get("CName") or "").strip()
        if code and name:
            items.append(
                {
                    "code": code,
                    "name": name,
                    "analysis": str(item.get("Analysis") or ""),
                }
            )
    return items


def fetch_kaipanla_concept_stock_mapping(
    *,
    timeout: float = 10.0,
    retries: int = 3,
    max_workers: int = 16,
    trade_date: str | None = None,
    stocks: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """获取开盘啦全部概念及全部 A 股与概念的映射关系。"""
    if stocks is None:
        stocks, used_date = fetch_kaipanla_stock_universe(
            trade_date=trade_date, timeout=timeout, retries=retries
        )
    else:
        used_date = trade_date or date.today().isoformat()

    stock_tags: dict[str, list[dict[str, str]]] = {}

    def worker(stock: dict[str, str]) -> tuple[str, list[dict[str, str]]]:
        return stock["code"], fetch_stock_concepts(
            stock["code"], timeout=timeout, retries=retries
        )

    with ThreadPoolExecutor(max_workers=max(1, max_workers)) as executor:
        for code, tags in executor.map(worker, stocks):
            stock_tags[code] = tags

    stock_by_code = {stock["code"]: stock for stock in stocks}
    concept_names: dict[str, str] = {}
    concept_members: dict[str, list[dict[str, str]]] = {}
    stock_concept_names: dict[str, list[str]] = {stock["code"]: [] for stock in stocks}
    total_links = 0

    for stock in stocks:
        code = stock["code"]
        seen: set[str] = set()
        for tag in stock_tags.get(code, []):
            ccode = tag["code"]
            cname = tag["name"]
            if ccode in seen:
                continue
            seen.add(ccode)
            concept_names.setdefault(ccode, cname)
            stock_concept_names[code].append(cname)
            concept_members.setdefault(ccode, []).append(dict(stock))
            total_links += 1

    concepts: list[dict[str, Any]] = []
    for ccode in sorted(concept_members):
        members = concept_members[ccode]
        concepts.append(
            {
                "code": ccode,
                "name": concept_names[ccode],
                "stock_count": len(members),
                "stocks": members,
            }
        )

    stock_entries: list[dict[str, Any]] = []
    for stock in stocks:
        names = stock_concept_names[stock["code"]]
        stock_entries.append(
            {
                "code": stock["code"],
                "name": stock["name"],
                "market": stock["market"],
                "concept_count": len(names),
                "concepts": names,
            }
        )

    market_counts = {key: 0 for key in MARKET_LABELS}
    for stock in stocks:
        market_counts[stock["market"]] += 1

    return {
        "source": "kaipanla",
        "source_name": "开盘啦/开盘红",
        "source_url": SOURCE_URL,
        "updated_at": now_iso(),
        "trade_date": used_date,
        "concept_count": len(concepts),
        "stock_count": len(stock_entries),
        "stock_with_concept_count": sum(
            1 for item in stock_entries if item["concept_count"] > 0
        ),
        "stock_without_concept_count": sum(
            1 for item in stock_entries if item["concept_count"] == 0
        ),
        "total_stock_links": total_links,
        "market_stock_counts": market_counts,
        "concepts": concepts,
        "stocks": stock_entries,
    }


class KaipanlaSectorDataSource(SectorDataSource):
    """开盘啦/开盘红板块数据源：通过个股 F10 概念题材聚合出全部概念板块。"""

    source_id = "kaipanla"
    source_name = "开盘啦/开盘红"
    implemented = True
    source_url = SOURCE_URL

    def __init__(
        self,
        timeout: float = 10.0,
        retries: int = 3,
        max_workers: int = 16,
        trade_date: str | None = None,
    ) -> None:
        self.timeout = timeout
        self.retries = retries
        self.max_workers = max_workers
        self.trade_date = trade_date

    def fetch_sectors(self) -> list[SectorInfo]:
        data = fetch_kaipanla_concept_stock_mapping(
            timeout=self.timeout,
            retries=self.retries,
            max_workers=self.max_workers,
            trade_date=self.trade_date,
        )
        items = [
            SectorInfo(
                source="kaipanla",
                code=concept["code"],
                name=concept["name"],
                category="concept",
                constituent_count=concept["stock_count"],
                extra={
                    "api": "StockF10Basic.GetConceptJXBKw23",
                    "trade_date": data["trade_date"],
                },
            )
            for concept in data["concepts"]
        ]
        if not items:
            raise RuntimeError("开盘啦概念板块解析失败：未找到任何概念")
        return items
