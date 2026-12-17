from pydantic import BaseModel


class ConceptItem(BaseModel):
    code: str
    name: str


class ConceptSourceGroup(BaseModel):
    source: str
    source_name: str
    count: int
    concepts: list[ConceptItem]


class ConceptSourcesResponse(BaseModel):
    sources: list[ConceptSourceGroup]
