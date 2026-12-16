from __future__ import annotations

from app.data_sources.sector.base import SectorDataSource, SectorInfo


class KaipanlaSectorDataSource(SectorDataSource):
    """开盘啦/开盘红板块数据源（预留位置，尚未实现）。"""

    source_id = "kaipanla"
    source_name = "开盘啦/开盘红"
    implemented = False

    def fetch_sectors(self) -> list[SectorInfo]:
        raise NotImplementedError("开盘啦/开盘红板块数据源尚未实现（预留位置）")
