from datetime import datetime, timezone

from app.data_sources.base import MarketDataSource
from app.schemas.stock import StockQuote

_MOCK_QUOTES = [
    StockQuote(
        symbol="600519",
        name="贵州茅台",
        price=1688.00,
        change=12.50,
        change_percent=0.75,
        volume=31200,
        updated_at=datetime.now(timezone.utc),
    ),
    StockQuote(
        symbol="300750",
        name="宁德时代",
        price=245.80,
        change=-3.20,
        change_percent=-1.28,
        volume=158400,
        updated_at=datetime.now(timezone.utc),
    ),
]


class MockMarketDataSource(MarketDataSource):
    async def list_quotes(self) -> list[StockQuote]:
        return _MOCK_QUOTES

    async def get_quote(self, symbol: str) -> StockQuote | None:
        return next((q for q in _MOCK_QUOTES if q.symbol == symbol), None)
