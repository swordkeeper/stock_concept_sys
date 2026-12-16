from app.data_sources.sector.base import SectorDataSource, SectorInfo
from app.data_sources.sector.kaipanla import KaipanlaSectorDataSource
from app.data_sources.sector.tdx import TdxSectorDataSource
from app.data_sources.sector.ths import ThsSectorDataSource


def get_sector_sources() -> dict[str, SectorDataSource]:
    """返回全部板块数据源，key 为 source_id。"""
    sources: list[SectorDataSource] = [
        ThsSectorDataSource(),
        TdxSectorDataSource(),
        KaipanlaSectorDataSource(),
    ]
    return {source.source_id: source for source in sources}


__all__ = [
    "SectorDataSource",
    "SectorInfo",
    "ThsSectorDataSource",
    "TdxSectorDataSource",
    "KaipanlaSectorDataSource",
    "get_sector_sources",
]
