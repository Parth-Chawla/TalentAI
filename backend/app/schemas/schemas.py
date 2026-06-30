from pydantic import BaseModel, EmailStr
from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime


# ── Auth ──────────────────────────────────────────────
class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None
    company: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: UUID
    email: str
    full_name: Optional[str]
    company: Optional[str]

    class Config:
        from_attributes = True


# ── Search ────────────────────────────────────────────
class SearchRequest(BaseModel):
    query: str
    max_results: int = 20
    include_realtime: bool = True


class ParsedRequirements(BaseModel):
    job_title: str
    skills: List[str]
    experience_min: Optional[float] = None
    experience_max: Optional[float] = None
    location: Optional[str] = None
    employment_type: Optional[str] = None
    remote_ok: bool = False
    additional_notes: Optional[str] = None


# ── Candidate ─────────────────────────────────────────
class CandidateOut(BaseModel):
    id: Optional[UUID] = None
    name: str
    current_role: Optional[str]
    company: Optional[str]
    location: Optional[str]
    skills: List[str] = []
    experience_years: Optional[float]
    sources: List[str] = []
    profile_links: Dict[str, str] = {}
    summary: Optional[str]
    recent_activity: Optional[str]
    match_score: float = 0.0
    match_reason: Optional[str]
    domain_expertise: List[str] = []
    is_open_to_work: Optional[bool]

    class Config:
        from_attributes = True


class SearchResponse(BaseModel):
    candidates: List[CandidateOut]
    total_found: int
    from_database: int
    from_realtime: int
    parsed_requirements: ParsedRequirements
    search_time_ms: int
