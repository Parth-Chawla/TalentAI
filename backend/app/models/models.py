from sqlalchemy import Column, String, Float, Integer, DateTime, Text, ARRAY, Boolean, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from pgvector.sqlalchemy import Vector
import uuid
from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String, unique=True, nullable=False, index=True)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String)
    company = Column(String)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Candidate(Base):
    __tablename__ = "candidates"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False, index=True)
    current_role = Column(String)
    company = Column(String)
    location = Column(String)
    email = Column(String)
    summary = Column(Text)
    skills = Column(ARRAY(String), default=[])
    experience_years = Column(Float, default=0)
    sources = Column(ARRAY(String), default=[])
    profile_links = Column(JSON, default={})
    recent_activity = Column(Text)
    domain_expertise = Column(ARRAY(String), default=[])
    is_open_to_work = Column(Boolean, default=None)
    # nomic-embed-text = 768 dims (free, local via Ollama)
    embedding = Column(Vector(768))
    raw_data = Column(JSON, default={})
    last_seen = Column(DateTime(timezone=True), server_default=func.now())
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class SearchHistory(Base):
    __tablename__ = "search_history"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=True)
    query = Column(Text, nullable=False)
    parsed_requirements = Column(JSON, default={})
    result_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
