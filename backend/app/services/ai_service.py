"""
AI service — 100% local via Ollama.
Models used:
  - llama3.2  (3B, fast) for JSON parsing and candidate scoring
  - nomic-embed-text for 768-dim embeddings (pgvector stores them)
"""
import json
import re
import httpx
from typing import List, Dict, Any, Tuple, Optional
from app.core.config import settings
from app.schemas.schemas import ParsedRequirements

OLLAMA = settings.OLLAMA_BASE_URL
LLM    = settings.OLLAMA_LLM_MODEL
EMBED  = settings.OLLAMA_EMBED_MODEL


async def _ollama_chat(prompt: str, expect_json: bool = False) -> str:
    """Single-turn chat with Ollama /api/generate."""
    payload = {
        "model": LLM,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.0,
            "num_predict": 512,
        },
    }
    if expect_json:
        payload["format"] = "json"

    async with httpx.AsyncClient(timeout=120) as client:
        resp = await client.post(f"{OLLAMA}/api/generate", json=payload)
        resp.raise_for_status()
        data = resp.json()
        return data.get("response", "").strip()


async def _parse_json_response(text: str) -> dict:
    """Robustly extract JSON even if the model wraps it in markdown."""
    # strip ```json ... ``` fences
    text = re.sub(r"```(?:json)?", "", text).strip().rstrip("`").strip()
    # find first { ... }
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group())
        except json.JSONDecodeError:
            pass
    return {}


async def parse_requirements(query: str) -> ParsedRequirements:
    """Extract structured hiring requirements from a natural language query."""
    prompt = f"""You are a recruitment assistant. Extract hiring requirements from the query below.
Return ONLY a JSON object with these exact keys (no explanation, no markdown):

{{
  "job_title": "string",
  "skills": ["skill1", "skill2"],
  "experience_min": <number or null>,
  "experience_max": <number or null>,
  "location": "<city/country or null>",
  "employment_type": "<Remote|On-site|Hybrid or null>",
  "remote_ok": <true or false>,
  "additional_notes": "<string or null>"
}}

Query: {query}

JSON:"""

    raw = await _ollama_chat(prompt, expect_json=True)
    data = await _parse_json_response(raw)

    # Fallbacks so we never crash
    return ParsedRequirements(
        job_title=data.get("job_title") or _guess_title(query),
        skills=data.get("skills") or _guess_skills(query),
        experience_min=_to_float(data.get("experience_min")),
        experience_max=_to_float(data.get("experience_max")),
        location=data.get("location"),
        employment_type=data.get("employment_type"),
        remote_ok=bool(data.get("remote_ok", False)),
        additional_notes=data.get("additional_notes"),
    )


async def get_embedding(text: str) -> List[float]:
    """Generate an embedding via Ollama nomic-embed-text (768-dim)."""
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            f"{OLLAMA}/api/embeddings",
            json={"model": EMBED, "prompt": text[:4000]},
        )
        resp.raise_for_status()
        return resp.json().get("embedding", [])


async def score_candidate(
    candidate: Dict[str, Any],
    requirements: ParsedRequirements,
) -> Tuple[float, str]:
    """Score a candidate 0-100 against requirements using Ollama."""
    cand_str = (
        f"Name: {candidate.get('name', '?')}\n"
        f"Role: {candidate.get('current_role', '?')}\n"
        f"Skills: {', '.join(candidate.get('skills', []))}\n"
        f"Experience: {candidate.get('experience_years', 0)} years\n"
        f"Location: {candidate.get('location', '?')}\n"
        f"Summary: {str(candidate.get('summary', ''))[:400]}"
    )
    req_str = (
        f"Job: {requirements.job_title}\n"
        f"Skills needed: {', '.join(requirements.skills)}\n"
        f"Experience: {requirements.experience_min or 0}+ years\n"
        f"Location: {requirements.location or 'Any'}\n"
        f"Remote: {requirements.remote_ok}"
    )

    prompt = f"""You are a recruiter scoring a candidate found via web search.
Return ONLY a JSON object like: {{"score": 75, "reason": "..."}}
Score 0-100. Reason must be 1-2 sentences.

IMPORTANT RULES:
- Experience showing 0.0 years means we could NOT extract it from the snippet, NOT that they have no experience. Do not penalize for this.
- Focus mainly on skill match between candidate skills and required skills.
- If candidate is from LinkedIn or GitHub and has relevant skills, score at least 50.
- Location mismatch is minor if remote_ok is True.
- A strong skill match should score 70-90 even without experience data.

CANDIDATE:
{cand_str}

JOB REQUIREMENTS:
{req_str}

JSON:"""

    try:
        raw = await _ollama_chat(prompt, expect_json=True)
        data = await _parse_json_response(raw)
        score = max(0.0, min(100.0, float(data.get("score", 0)))) / 100.0
        reason = str(data.get("reason", "")).strip() or "Score based on skill and experience overlap."
        return score, reason
    except Exception as e:
        print(f"Scoring error: {e}")
        # Fallback: keyword overlap score
        return _keyword_score(candidate, requirements)


async def build_search_queries(requirements: ParsedRequirements) -> List[str]:
    """Generate search queries targeting people profiles AND LinkedIn hiring posts."""
    title = requirements.job_title
    skills = " ".join(requirements.skills[:2])
    loc = requirements.location or ""

    skill1 = requirements.skills[0] if requirements.skills else title
    skill2 = requirements.skills[1] if len(requirements.skills) > 1 else ""

    queries = [
        # LinkedIn profiles
        f'site:linkedin.com/in "{title}" {skill1} {loc}',
        f'site:linkedin.com/in {title} {skill2} {loc}',
        # GitHub profiles with real names
        f'site:github.com "{title}" {skill1} {loc}',
        # Wellfound
        f'site:wellfound.com/u {title} {skill1}',
        # LinkedIn hiring posts
        f'site:linkedin.com/posts "hiring" "{title}" "interested"',
        f'site:linkedin.com/posts "we are hiring" "{title}" {loc}',
        # Dev blogs
        f'site:dev.to {title} {skill1}',
    ]
    return [q for q in queries if q.strip()]


# ── Fallbacks ─────────────────────────────────────────────────
def _keyword_score(candidate: Dict, req: ParsedRequirements) -> Tuple[float, str]:
    skills_lower = [s.lower() for s in candidate.get("skills", [])]
    req_skills_lower = [s.lower() for s in req.skills]
    if not req_skills_lower:
        return 0.4, "No specific skills required."
    matches = sum(1 for s in req_skills_lower if any(s in cs or cs in s for cs in skills_lower))
    score = matches / len(req_skills_lower)
    return round(score, 2), f"Matched {matches}/{len(req_skills_lower)} required skills."


def _guess_title(query: str) -> str:
    titles = ["Engineer", "Developer", "Scientist", "Analyst", "Designer", "Manager", "Architect"]
    for t in titles:
        if t.lower() in query.lower():
            words = query.lower().split(t.lower())
            prefix = words[0].strip().split()[-1] if words[0].strip() else ""
            return f"{prefix.title()} {t}".strip()
    return "Software Engineer"


def _guess_skills(query: str) -> List[str]:
    known = ["Python", "JavaScript", "TypeScript", "React", "Node.js", "FastAPI",
             "Django", "LangChain", "RAG", "LLM", "TensorFlow", "PyTorch",
             "Docker", "Kubernetes", "AWS", "PostgreSQL", "MongoDB", "Redis",
             "Next.js", "Vue", "Go", "Rust", "Java", "C++", "Flutter"]
    return [s for s in known if s.lower() in query.lower()][:8]


def _to_float(v: Any) -> Optional[float]:
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None