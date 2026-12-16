from abc import ABC, abstractmethod

from app.schemas.stock import StockQuote


class MarketDataSource(ABC):
    """行情数据源抽象，接入真实数据源时实现该接口即可。"""

    @abstractmethod
    async def list_quotes(self) -> list[StockQuote]:
        raise NotImplementedError

    @abstractmethod
    async def get_quote(self, symbol: str) -> StockQuote | None:
        raise NotImplementedError
