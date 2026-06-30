import asyncio
from typing import List, Dict, Any, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, text

from app.models.models import Candidate
from app.schemas.schemas import ParsedRequirements
from app.services.ai_service import get_embedding


# Junk names that should never be stored as candidates
JUNK_NAME_PATTERNS = [
    r"^(best|top|free|learn|guide|tutorial|course|training|jobs?|hiring|how to|intro|full guide|advance|entry level)",
    r"(job board|job listing|online training|online course|certification|bootcamp)",
    r"^\d+\s+(best|top|ways|tips)",
    r"^(topics?|tags?|categories|index|home|about|contact|blog|news|resources?|open linked|react jobs|node js react|react node(\.?js)?|python developer linked)$",
    r"(developer linked|job board|online training|full guide|advance your|missing pub)",
]

import re as _re

def _is_junk_candidate(name: str) -> bool:
    name_lower = name.lower().strip()
    for pat in JUNK_NAME_PATTERNS:
        if _re.search(pat, name_lower, _re.IGNORECASE):
            return True
    # Must look like a real name: 2-4 words, mostly alphabetic
    words = name.split()
    if len(words) < 2 or len(words) > 5:
        return True
    if any(c.isdigit() for c in name):
        return True
    return False


async def upsert_candidate(db: AsyncSession, candidate_data: Dict) -> Candidate:
    """Insert or update a candidate, merging skills/sources."""
    name = candidate_data.get("name", "").strip()
    if not name:
        return None
    if _is_junk_candidate(name):
        return None

    stmt = select(Candidate).where(Candidate.name == name)
    result = await db.execute(stmt)
    existing = result.scalar_one_or_none()

    if existing:
        merged_skills = list(set((existing.skills or []) + candidate_data.get("skills", [])))
        merged_sources = list(set((existing.sources or []) + candidate_data.get("sources", [])))
        merged_links = {**(existing.profile_links or {}), **candidate_data.get("profile_links", {})}

        existing.skills = merged_skills
        existing.sources = merged_sources
        existing.profile_links = merged_links
        if candidate_data.get("current_role"):
            existing.current_role = candidate_data["current_role"]
        if candidate_data.get("location"):
            existing.location = candidate_data["location"]
        if candidate_data.get("experience_years"):
            existing.experience_years = candidate_data["experience_years"]
        if candidate_data.get("summary") and not existing.summary:
            existing.summary = candidate_data["summary"]
        await db.commit()
        await db.refresh(existing)
        return existing

    # Generate embedding for new candidate
    embedding_text = (
        f"{name} "
        f"{candidate_data.get('current_role', '')} "
        f"{' '.join(candidate_data.get('skills', []))} "
        f"{candidate_data.get('summary', '')}"
    )
    try:
        embedding = await get_embedding(embedding_text)
    except Exception as e:
        print(f"Embedding error: {e}")
        embedding = None

    c = Candidate(
        name=name,
        current_role=candidate_data.get("current_role"),
        company=candidate_data.get("company"),
        location=candidate_data.get("location"),
        email=candidate_data.get("email"),
        summary=candidate_data.get("summary"),
        skills=candidate_data.get("skills", []),
        experience_years=candidate_data.get("experience_years", 0),
        sources=candidate_data.get("sources", []),
        profile_links=candidate_data.get("profile_links", {}),
        recent_activity=candidate_data.get("recent_activity"),
        domain_expertise=candidate_data.get("domain_expertise", []),
        is_open_to_work=candidate_data.get("is_open_to_work"),
        embedding=embedding,
        raw_data=candidate_data.get("raw_data", {}),
    )
    db.add(c)
    await db.commit()
    await db.refresh(c)
    return c


async def semantic_search(
    db: AsyncSession,
    requirements: ParsedRequirements,
    limit: int = 30,
) -> List[Candidate]:
    """Vector similarity search in pgvector."""
    query_text = (
        f"{requirements.job_title} "
        f"{' '.join(requirements.skills)} "
        f"{requirements.location or ''}"
    )
    try:
        embedding = await get_embedding(query_text)
        if not embedding:
            return await keyword_search(db, requirements, limit)

        embedding_str = "[" + ",".join(str(round(x, 6)) for x in embedding) + "]"
        sql = text(f"""
            SELECT id
            FROM candidates
            WHERE embedding IS NOT NULL
            ORDER BY embedding <=> '{embedding_str}'::vector
            LIMIT :limit
        """)
        result = await db.execute(sql, {"limit": limit})
        ids = [row.id for row in result.fetchall()]
        if not ids:
            return []
        candidates = []
        for cid in ids:
            c = await db.get(Candidate, cid)
            if c:
                candidates.append(c)
        return candidates
    except Exception as e:
        print(f"Vector search error: {e}, falling back to keyword search")
        return await keyword_search(db, requirements, limit)


async def keyword_search(
    db: AsyncSession,
    requirements: ParsedRequirements,
    limit: int = 30,
) -> List[Candidate]:
    """Fallback: return recent candidates when vector search is unavailable."""
    stmt = select(Candidate).order_by(Candidate.created_at.desc()).limit(limit)
    result = await db.execute(stmt)
    return result.scalars().all()


async def get_all_candidates(db: AsyncSession, skip: int = 0, limit: int = 50) -> List[Candidate]:
    stmt = select(Candidate).order_by(Candidate.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(stmt)
    return result.scalars().all()


async def count_candidates(db: AsyncSession) -> int:
    result = await db.execute(select(func.count()).select_from(Candidate))
    return result.scalar() or 0