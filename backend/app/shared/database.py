"""Shared SQLAlchemy base, metadata conventions, and async session lifecycle.

Compatible with PgBouncer transaction pooling (disable asyncpg prepared statement
cache and use NullPool when ``db_use_pgbouncer`` is enabled).
"""

from collections.abc import AsyncGenerator
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import DateTime, MetaData, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.pool import NullPool

from app.core.config import get_settings

NAMING_CONVENTION: dict[str, str] = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Declarative base for all ERANDS SQLAlchemy models."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class UUIDPrimaryKeyMixin:
    """UUID primary key generated client-side."""

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )


class TimestampMixin:
    """UTC timezone-aware created_at and updated_at columns."""

    created_at: Mapped[Any] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[Any] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


def build_async_engine(
    database_url: str | None = None,
    *,
    use_pgbouncer: bool | None = None,
    echo: bool | None = None,
) -> AsyncEngine:
    """Create a configured SQLAlchemy AsyncEngine."""
    settings = get_settings()
    url = database_url or settings.database_url
    pgbouncer = settings.db_use_pgbouncer if use_pgbouncer is None else use_pgbouncer
    sql_echo = settings.db_echo if echo is None else echo

    kwargs: dict[str, Any] = {
        "echo": sql_echo,
        "pool_pre_ping": True,
    }
    if pgbouncer:
        # Under PgBouncer transaction pooling, prepared statements cannot safely
        # persist across server connections, and client pooling should be avoided.
        kwargs["poolclass"] = NullPool
        kwargs["connect_args"] = {"statement_cache_size": 0}
    else:
        kwargs["pool_size"] = 5
        kwargs["max_overflow"] = 10

    return create_async_engine(url, **kwargs)


_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def get_engine() -> AsyncEngine:
    """Lazily create and return the shared runtime AsyncEngine."""
    global _engine
    if _engine is None:
        _engine = build_async_engine()
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Lazily create and return the shared async session factory."""
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(
            bind=get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
        )
    return _session_factory


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency yielding a short-lived async database session."""
    session_factory = get_session_factory()
    async with session_factory() as session:
        yield session
