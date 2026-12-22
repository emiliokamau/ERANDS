"""Central Alembic migration environment for Erands.

Always uses `DATABASE_DIRECT_URL` (direct PostgreSQL connection, never PgBouncer).
"""

from logging.config import fileConfig
import os
from pathlib import Path
import sys

from alembic import context
from sqlalchemy import engine_from_config, pool

# Ensure `backend/` is importable so Alembic can load SQLAlchemy metadata.
REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402
from app.shared.database import Base  # noqa: E402

# Import feature models here so Base.metadata includes all owned tables.
import app.modules.profiles.models  # noqa: E402, F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _get_direct_url() -> str:
    url = os.environ.get("DATABASE_DIRECT_URL") or get_settings().DATABASE_DIRECT_URL
    if not url:
        raise RuntimeError(
            "DATABASE_DIRECT_URL is not configured; set it in .env or environment variables."
        )
    return url


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode (SQL generation without DB connection)."""
    url = _get_direct_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode using a direct PostgreSQL connection."""
    configuration = config.get_section(config.config_ini_section, {})
    configuration["sqlalchemy.url"] = _get_direct_url()

    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
