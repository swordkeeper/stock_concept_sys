from fastapi import APIRouter, HTTPException

from app.schemas.stock import StockQuote
from app.services.stock_service import StockService, get_stock_service

router = APIRouter()


@router.get("/quotes", response_model=list[StockQuote])
async def list_quotes() -> list[StockQuote]:
    service: StockService = get_stock_service()
    return await service.list_quotes()


@router.get("/{symbol}/quote", response_model=StockQuote)
async def get_quote(symbol: str) -> StockQuote:
    service: StockService = get_stock_service()
    quote = await service.get_quote(symbol)
    if quote is None:
        raise HTTPException(status_code=404, detail=f"未知股票代码: {symbol}")
    return quote
