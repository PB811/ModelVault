# ModelVault Agent Instructions

## Project Shape

ModelVault is an MLOps learning platform for artifact and model weight versioning.

- `backend/` contains the FastAPI API, Typer CLI, SQLAlchemy models, domain services, Alembic setup, and backend tests.
- `frontend/` contains the React/Vite dashboard.
- `examples/` contains sklearn and PyTorch demo training/logging scripts.
- `docs/` contains architecture and learning notes.

## Working Rules

- Keep business rules in `backend/src/modelvault/services/`; API routers and CLI commands should call those services instead of duplicating logic.
- Preserve content-addressed artifact behavior: blobs are identified by SHA-256 and artifact versions point to immutable blobs.
- Keep RBAC and audit behavior explicit for mutating operations: uploads, model registration, promotion requests, approvals, and membership changes.
- Do not commit generated dependency/build/runtime folders such as `backend/.venv/`, `frontend/node_modules/`, `frontend/dist/`, caches, or local object storage data.
- Do not add tool attribution lines to commits or files.

## Backend

- Use Python 3.11+ style typing and SQLAlchemy 2.0 patterns.
- Run backend checks from `backend/`:

```bash
.venv/bin/python -m pytest tests
.venv/bin/ruff check src tests
```

- If dependencies are missing, create/use `backend/.venv` and install with:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e .[dev]
```

## Frontend

- Keep the first screen as the actual operational dashboard, not a landing page.
- Use dense, scannable MLOps workflows: runs, artifacts, registry, approvals, audit, and lineage.
- Run frontend checks from `frontend/`:

```bash
npm install
npm run build
```

## Local Stack

Use Docker Compose from the project root for the production-shaped local environment:

```bash
docker compose up --build
```

Expected local services:

- API: `http://localhost:8000`
- UI: `http://localhost:5173`
- MinIO console: `http://localhost:9001`
