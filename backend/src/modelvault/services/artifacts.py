from __future__ import annotations

import hashlib
from tempfile import SpooledTemporaryFile
from typing import BinaryIO

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from modelvault.models import ArtifactBlob, ArtifactVersion, ProjectRole, User
from modelvault.services.audit import record_audit
from modelvault.services.rbac import require_project_role
from modelvault.services.storage import BlobStorage, storage_key


def spool_and_hash(source: BinaryIO) -> tuple[SpooledTemporaryFile, str, int]:
    hasher = hashlib.sha256()
    size = 0
    spool = SpooledTemporaryFile(max_size=64 * 1024 * 1024)
    while chunk := source.read(1024 * 1024):
        hasher.update(chunk)
        size += len(chunk)
        spool.write(chunk)
    spool.seek(0)
    return spool, hasher.hexdigest(), size


def create_artifact_version(
    session: Session,
    storage: BlobStorage,
    user: User,
    project_id: str,
    name: str,
    artifact_type: str,
    content: BinaryIO,
    run_id: str | None = None,
    tags: list[str] | None = None,
    metadata: dict | None = None,
    content_type: str | None = None,
) -> ArtifactVersion:
    require_project_role(session, user, project_id, ProjectRole.contributor)
    spool, sha256, size = spool_and_hash(content)
    key = storage_key(sha256)

    blob = session.get(ArtifactBlob, sha256)
    if not blob:
        storage.put(key, spool, content_type=content_type)
        blob = ArtifactBlob(
            sha256=sha256,
            size_bytes=size,
            storage_key=key,
            content_type=content_type,
        )
        session.add(blob)

    current_version = session.scalar(
        select(func.max(ArtifactVersion.version)).where(
            ArtifactVersion.project_id == project_id,
            ArtifactVersion.name == name,
        )
    )
    artifact = ArtifactVersion(
        project_id=project_id,
        run_id=run_id,
        blob_sha256=sha256,
        name=name,
        artifact_type=artifact_type,
        version=(current_version or 0) + 1,
        tags=tags or [],
        metadata_=metadata or {},
        created_by_id=user.id,
    )
    session.add(artifact)
    session.flush()
    record_audit(
        session,
        user,
        "artifact.uploaded",
        "artifact_version",
        artifact.id,
        {"name": name, "version": artifact.version, "sha256": sha256},
    )
    return artifact
