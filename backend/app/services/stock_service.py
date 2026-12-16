from app.data_sources.base import MarketDataSource
from app.data_sources.mock_source import MockMarketDataSource
from app.schemas.stock import StockQuote


class StockService:
    def __init__(self, source: MarketDataSource) -> None:
        self._source = source

    async def list_quotes(self) -> list[StockQuote]:
        return await self._source.list_quotes()

    async def get_quote(self, symbol: str) -> StockQuote | None:
        return await self._source.get_quote(symbol)


_service: StockService | None = None


def get_stock_service() -> StockService:
    global _service
    if _service is None:
        _service = StockService(source=MockMarketDataSource())
    return _service
