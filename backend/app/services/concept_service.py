from app.schemas.concept import ConceptItem, ConceptSourceGroup, ConceptSourcesResponse
from app.storage.file_store import FileStore

# 页面固定按“同花顺 → 通达信 → 开盘啦”的顺序展示
SOURCE_ORDER = [
    ("ths", "同花顺"),
    ("tdx", "通达信"),
    ("kaipanla", "开盘啦"),
]


class ConceptService:
    def __init__(self, store: FileStore | None = None) -> None:
        self._store = store or FileStore()

    def list_sources(self) -> ConceptSourcesResponse:
        """读取三个数据源筛选后的概念板块列表。"""
        groups: list[ConceptSourceGroup] = []
        for source_id, source_name in SOURCE_ORDER:
            rows = self._store.load_sectors(source_id)
            concepts = [
                ConceptItem(code=row["code"], name=row["name"])
                for row in rows
                if row.get("name")
            ]
            groups.append(
                ConceptSourceGroup(
                    source=source_id,
                    source_name=source_name,
                    count=len(concepts),
                    concepts=concepts,
                )
            )
        return ConceptSourcesResponse(sources=groups)


_service: ConceptService | None = None


def get_concept_service() -> ConceptService:
    global _service
    if _service is None:
        _service = ConceptService()
    return _service
