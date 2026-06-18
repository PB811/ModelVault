# ModelVault Architecture

ModelVault separates artifact versioning concerns into five layers:

1. API and CLI entrypoints accept user workflows.
2. Domain services enforce RBAC, versioning, registry lifecycle, approvals, and audit events.
3. SQLAlchemy models store metadata in Postgres.
4. Storage adapters write immutable blobs to S3-compatible object storage.
5. React renders operational views for runs, artifacts, registry stages, approvals, and audit history.

Artifacts are content-addressed by SHA-256. Multiple artifact versions can point to the same blob, so repeated uploads deduplicate automatically while preserving version history and tags.

The CLI and React app do not implement business rules. They call the same FastAPI routes, which use the shared service layer.
