"""Shared SQLAlchemy engine, session factory, and declarative base.

Configured for PgBouncer transaction-pooling compatibility:
- Short-lived sessions (closed immediately after request/unit of work)
- No session-level SET commands or session advisory locks
- Disables server-side prepared statements when drivers support them
- Uses NullPool for PgBouncer-routed PostgreSQL URLs to avoid double-pooling
"""

from collections.abc import Generator
from typing import Any

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Shared SQLAlchemy declarative base for all Erands modules."""


def build_engine(database_url: str | None = None) -> Engine:
    """Create a SQLAlchemy engine compatible with PgBouncer transaction pooling."""
    url = database_url or get_settings().DATABASE_URL
    if not url:
        raise RuntimeError(
            "DATABASE_URL is not configured; set it in .env or environment variables."
        )
    kwargs: dict[str, Any] = {"pool_pre_ping": True}

    if url.startswith("postgresql"):
        # PgBouncer handles connection pooling in transaction mode; avoid double pooling.
        kwargs["poolclass"] = NullPool
        if "+psycopg://" in url:
            kwargs["connect_args"] = {"prepare_threshold": None}
        elif "+asyncpg://" in url:
            kwargs["connect_args"] = {"statement_cache_size": 0}
    elif url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}

    return create_engine(url, **kwargs)


_engine: Engine | None = None
_SessionLocal: sessionmaker[Session] | None = None


def get_engine() -> Engine:
    """Return the lazily initialized shared SQLAlchemy engine."""
    global _engine
    if _engine is None:
        _engine = build_engine()
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    """Return the lazily initialized shared sessionmaker."""
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(
            bind=get_engine(),
            autoflush=False,
            autocommit=False,
            expire_on_commit=False,
        )
    return _SessionLocal


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a short-lived database session."""
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()
