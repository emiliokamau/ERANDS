# ERANDS

ERANDS is a full-stack project scaffold organized into separate `frontend/` and `backend/` projects, with shared database, infrastructure, documentation, and test resources at the repository root.

## Project layout

- `frontend/` — React, TypeScript, and Vite project setup.
- `backend/` — FastAPI project setup and module structure.
- `database/` — Alembic configuration, migrations, seeds, and SQL resources.
- `infra/` — local infrastructure configuration.
- `docs/` — feature, architecture, API, and runbook documentation.
- `tests/` — end-to-end tests and shared fixtures.

## Local services

Copy `.env.example` to `.env`, then start PostgreSQL and Redis with `docker compose up -d postgres redis`.

Frontend and backend source files are intentionally left as placeholders for implementation.
