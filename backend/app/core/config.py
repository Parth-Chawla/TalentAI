from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # Ollama
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_LLM_MODEL: str = "llama3.2"
    OLLAMA_EMBED_MODEL: str = "nomic-embed-text"

    # Optional paid search boost
    SERPAPI_KEY: str = ""

    # DB
    DATABASE_URL: str = "postgresql+asyncpg://talent:talent123@localhost:5432/talentdb"
    SYNC_DATABASE_URL: str = "postgresql://talent:talent123@localhost:5432/talentdb"

    # Auth
    SECRET_KEY: str = "change-me-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # CORS
    BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:3000"]

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
