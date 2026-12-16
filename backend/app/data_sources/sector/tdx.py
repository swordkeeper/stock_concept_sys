from __future__ import annotations

from app.data_sources.sector.base import SectorDataSource, SectorInfo


class TdxSectorDataSource(SectorDataSource):
    """通达信板块数据源（预留位置，尚未实现）。"""

    source_id = "tdx"
    source_name = "通达信"
    implemented = False

    def fetch_sectors(self) -> list[SectorInfo]:
        raise NotImplementedError("通达信板块数据源尚未实现（预留位置）")
