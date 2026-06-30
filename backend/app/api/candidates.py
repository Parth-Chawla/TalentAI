from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID

from app.core.database import get_db
from app.models.models import Candidate
from app.schemas.schemas import CandidateOut
from app.services.candidate_service import get_all_candidates, count_candidates
from typing import List

router = APIRouter(prefix="/candidates", tags=["candidates"])


@router.get("/", response_model=List[CandidateOut])
async def list_candidates(
    skip: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    candidates = await get_all_candidates(db, skip=skip, limit=limit)
    return [
        CandidateOut(
            id=c.id, name=c.name, current_role=c.current_role,
            company=c.company, location=c.location, skills=c.skills or [],
            experience_years=c.experience_years, sources=c.sources or [],
            profile_links=c.profile_links or {}, summary=c.summary,
            recent_activity=c.recent_activity, match_score=0.0,
            domain_expertise=c.domain_expertise or [],
            is_open_to_work=c.is_open_to_work,
        )
        for c in candidates
    ]


@router.get("/count")
async def candidate_count(db: AsyncSession = Depends(get_db)):
    count = await count_candidates(db)
    return {"count": count}


@router.get("/{candidate_id}", response_model=CandidateOut)
async def get_candidate(candidate_id: UUID, db: AsyncSession = Depends(get_db)):
    c = await db.get(Candidate, candidate_id)
    if not c:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return CandidateOut(
        id=c.id, name=c.name, current_role=c.current_role,
        company=c.company, location=c.location, skills=c.skills or [],
        experience_years=c.experience_years, sources=c.sources or [],
        profile_links=c.profile_links or {}, summary=c.summary,
        recent_activity=c.recent_activity, match_score=0.0,
        domain_expertise=c.domain_expertise or [],
        is_open_to_work=c.is_open_to_work,
    )
