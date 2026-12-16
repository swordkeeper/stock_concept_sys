from datetime import datetime

from pydantic import BaseModel


class StockQuote(BaseModel):
    symbol: str
    name: str
    price: float
    change: float
    change_percent: float
    volume: int
    updated_at: datetime
