"""Central application configuration using Pydantic Settings."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_REPO_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    """Application settings loaded from environment variables or `.env`."""

    model_config = SettingsConfigDict(
        env_file=str(_REPO_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Erands API"
    ENVIRONMENT: Literal["development", "test", "staging", "production"] = "development"

    # Runtime database URL (routed through PgBouncer in transaction-pooling mode)
    DATABASE_URL: str = ""
    # Direct PostgreSQL URL used strictly by Alembic migrations (never PgBouncer)
    DATABASE_DIRECT_URL: str = ""

    REDIS_URL: str = ""
    CELERY_BROKER_URL: str = ""

    # Feature 02 Vibe Card cache TTL (DRIFT-005: 60-180s)
    VIBE_CARD_CACHE_TTL_SECONDS: int = 120

    # Global API rate limiter settings
    API_RATE_LIMIT_ENABLED: bool = True
    API_RATE_LIMIT_REQUESTS_PER_MINUTE: int = 120

    FRONTEND_ORIGIN: str = "http://localhost:5173"
    CORS_ALLOWED_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    @model_validator(mode="after")
    def _validate_security_settings(self) -> "Settings":
        if "*" in self.CORS_ALLOWED_ORIGINS:
            raise ValueError(
                "Wildcard '*' is forbidden in CORS_ALLOWED_ORIGINS when allow_credentials=True."
            )
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
