from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class SectorInfo:
    """统一的板块信息模型，各数据源获取结果都转换为该结构。"""

    source: str
    code: str
    name: str
    category: str
    change_percent: float | None = None
    total_volume: float | None = None
    total_amount: float | None = None
    net_inflow: float | None = None
    up_count: int | None = None
    down_count: int | None = None
    avg_price: float | None = None
    constituent_count: int | None = None
    lead_stock_name: str | None = None
    lead_stock_symbol: str | None = None
    lead_stock_price: float | None = None
    lead_stock_change_percent: float | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class SectorDataSource(ABC):
    """板块数据源抽象。新增数据源时继承本类并实现 fetch_sectors。"""

    source_id: str = ""
    source_name: str = ""
    implemented: bool = True

    @abstractmethod
    def fetch_sectors(self) -> list[SectorInfo]:
        raise NotImplementedError
