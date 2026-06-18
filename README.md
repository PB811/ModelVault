# ModelVault

ModelVault is a production-shaped MLOps learning project for artifact and model weight versioning. It includes a FastAPI backend, Typer CLI, React dashboard, Postgres metadata, MinIO object storage, RBAC, promotion approvals, and audit history.

## Quick Start

```bash
cp .env.example .env
docker compose up --build
```

Open:

- API: http://localhost:8000/docs
- UI: http://localhost:5173
- MinIO console: http://localhost:9001

Bootstrap the first owner:

```bash
cd backend
pip install -e .
modelvault init http://localhost:8000
modelvault bootstrap admin@example.com --org-name "Demo Org" --org-slug demo
```

Create a project after bootstrap:

```bash
modelvault whoami
# Get the org id from: curl -H "Authorization: Bearer <token>" http://localhost:8000/auth/orgs
modelvault project create <org-id> "Fraud Models" fraud-models
```

## What It Teaches

- Content-addressed artifact storage with SHA-256 hashes.
- Metadata/version separation: blobs, artifact versions, runs, and registry versions.
- MLOps lineage from training run to artifact to model registry.
- Production-like service boundaries with API, CLI, UI, Postgres, and MinIO.
- RBAC and approval workflows for promotion into production.

## Main Commands

```bash
modelvault run log <project-id> baseline --framework sklearn --metrics '{"f1":0.91}'
modelvault artifact upload <project-id> model.pkl --artifact-type weights --tags '["sklearn"]'
modelvault model register <project-id> fraud-detector <artifact-version-id>
modelvault model promote-request <model-version-id> production --reason "beats current champion"
modelvault approvals approve <promotion-request-id>
```

## Development Notes

The backend auto-creates tables in development for fast learning. Alembic is configured so you can switch to explicit migrations as the schema stabilizes.

Run backend tests:

```bash
cd backend
pip install -e .[dev]
pytest
```
