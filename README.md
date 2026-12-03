# ERANDS

ERANDS is a full-stack application scaffold organized into separate `frontend/` and `backend/` projects, with shared database, infrastructure, documentation, and test resources at the repository root.

## Project layout

- `frontend/` — React, TypeScript, and Vite application.
- `backend/` — FastAPI application and Python tests.
- `database/` — Alembic configuration, migrations, seeds, and SQL resources.
- `infra/` — local infrastructure configuration.
- `docs/` — feature, architecture, API, and runbook documentation.
- `tests/` — end-to-end tests and shared fixtures.

## Getting started

Copy `.env.example` to `.env` and adjust values for your environment. Start the local PostgreSQL and Redis services with `docker compose up -d postgres redis`.

Run the backend from `backend/`:

```sh
python -m venv .venv
. .venv/bin/activate
pip install -e '.[dev]'
uvicorn app.main:app --reload
```

Run the frontend from `frontend/`:

```sh
npm install
npm run dev
```

The API health endpoint is available at `http://localhost:8000/api/v1/health`; the frontend dev server runs at `http://localhost:5173`.
