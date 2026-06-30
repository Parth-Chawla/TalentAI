import asyncio
import time
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.schemas import SearchRequest, SearchResponse, CandidateOut, ParsedRequirements
from app.services.ai_service import parse_requirements, score_candidate, build_search_queries
from app.services.search_service import discover_candidates
from app.services.candidate_service import semantic_search, upsert_candidate
from app.models.models import SearchHistory, Candidate


async def run_search(
    db: AsyncSession,
    request: SearchRequest,
) -> SearchResponse:
    start = time.time()

    # 1. Parse natural language requirements
    requirements = await parse_requirements(request.query)

    # 2. Fetch from DB (semantic search)
    db_candidates = await semantic_search(db, requirements, limit=30)
    from_db = len(db_candidates)

    # 3. Real-time web discovery
    realtime_candidates = []
    if request.include_realtime:
        queries = await build_search_queries(requirements)
        raw_results = await discover_candidates(queries, requirements)

        # Save discovered candidates to DB
        save_tasks = [upsert_candidate(db, c) for c in raw_results[:15]]
        saved = await asyncio.gather(*save_tasks, return_exceptions=True)
        realtime_candidates = [c for c in saved if isinstance(c, Candidate)]

    from_realtime = len(realtime_candidates)

    # 4. Merge + deduplicate
    all_candidates = _deduplicate(db_candidates + realtime_candidates)

    # 5. Score all candidates concurrently
    score_tasks = [
        score_candidate(
            {
                "name": c.name,
                "current_role": c.current_role,
                "skills": c.skills or [],
                "experience_years": c.experience_years,
                "location": c.location,
                "summary": c.summary,
                "recent_activity": c.recent_activity,
            },
            requirements,
        )
        for c in all_candidates[:request.max_results]
    ]
    scores = await asyncio.gather(*score_tasks, return_exceptions=True)

    # 6. Build output
    results: List[CandidateOut] = []
    for c, score_result in zip(all_candidates[:request.max_results], scores):
        if isinstance(score_result, Exception):
            score, reason = 0.0, "Scoring unavailable"
        else:
            score, reason = score_result

        results.append(CandidateOut(
            id=c.id,
            name=c.name,
            current_role=c.current_role,
            company=c.company,
            location=c.location,
            skills=c.skills or [],
            experience_years=c.experience_years,
            sources=c.sources or [],
            profile_links=c.profile_links or {},
            summary=c.summary,
            recent_activity=c.recent_activity,
            match_score=score,
            match_reason=reason,
            domain_expertise=c.domain_expertise or [],
            is_open_to_work=c.is_open_to_work,
        ))

    # Sort by score
    results.sort(key=lambda x: x.match_score, reverse=True)

    # 7. Log search
    history = SearchHistory(
        query=request.query,
        parsed_requirements=requirements.model_dump(),
        result_count=len(results),
    )
    db.add(history)
    await db.commit()

    elapsed_ms = int((time.time() - start) * 1000)

    return SearchResponse(
        candidates=results,
        total_found=len(results),
        from_database=from_db,
        from_realtime=from_realtime,
        parsed_requirements=requirements,
        search_time_ms=elapsed_ms,
    )


def _deduplicate(candidates: List[Candidate]) -> List[Candidate]:
    seen_ids = set()
    seen_names = set()
    unique = []
    for c in candidates:
        key = str(c.id)
        name_key = c.name.lower().strip()
        if key not in seen_ids and name_key not in seen_names:
            seen_ids.add(key)
            seen_names.add(name_key)
            unique.append(c)
    return unique
