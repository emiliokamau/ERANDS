"""Application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the ERANDS FastAPI backend."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    frontend_origin: str = "http://localhost:5173"

    # Runtime DB URL (PgBouncer transaction pool in deployed environments)
    database_url: str = "postgresql+asyncpg://erands:erands@localhost:5432/erands"
    # Optional direct DB URL for migrations/admin traffic bypassing PgBouncer
    migration_database_url: str | None = None
    # Set true when connecting through PgBouncer transaction pooling
    db_use_pgbouncer: bool = False
    db_echo: bool = False

    redis_url: str = "redis://localhost:6379/0"

    @property
    def effective_migration_database_url(self) -> str:
        """Return the direct migration URL if configured, otherwise DATABASE_URL."""
        return self.migration_database_url or self.database_url


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
