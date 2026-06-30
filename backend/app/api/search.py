from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.schemas import SearchRequest, SearchResponse
from app.services.search_orchestrator import run_search

router = APIRouter(prefix="/search", tags=["search"])


@router.post("/", response_model=SearchResponse)
async def search_candidates(
    request: SearchRequest,
    db: AsyncSession = Depends(get_db),
):
    """Main search endpoint — parses requirements, searches DB + web, ranks results."""
    return await run_search(db, request)
