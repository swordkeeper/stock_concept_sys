from fastapi import APIRouter

from app.schemas.concept import ConceptSourcesResponse
from app.services.concept_service import ConceptService, get_concept_service

router = APIRouter()


@router.get("/sources", response_model=ConceptSourcesResponse)
async def list_concept_sources() -> ConceptSourcesResponse:
    service: ConceptService = get_concept_service()
    return service.list_sources()
