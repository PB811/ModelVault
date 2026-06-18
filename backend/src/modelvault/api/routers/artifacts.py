import json

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from modelvault.api.deps import get_blob_storage, get_current_user
from modelvault.db import get_session
from modelvault.models import ArtifactVersion, ProjectRole, User
from modelvault.schemas import ArtifactRead
from modelvault.services.artifacts import create_artifact_version
from modelvault.services.rbac import require_project_role
from modelvault.services.storage import BlobStorage

router = APIRouter()


@router.post("", response_model=ArtifactRead)
def upload_artifact(
    project_id: str = Form(),
    name: str = Form(),
    artifact_type: str = Form("artifact"),
    run_id: str | None = Form(None),
    tags_json: str = Form("[]"),
    metadata_json: str = Form("{}"),
    file: UploadFile = File(),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
    storage: BlobStorage = Depends(get_blob_storage),
) -> ArtifactVersion:
    try:
        tags = json.loads(tags_json)
        metadata = json.loads(metadata_json)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid JSON") from exc

    artifact = create_artifact_version(
        session=session,
        storage=storage,
        user=current_user,
        project_id=project_id,
        name=name,
        artifact_type=artifact_type,
        run_id=run_id or None,
        content=file.file,
        tags=tags,
        metadata=metadata,
        content_type=file.content_type,
    )
    session.commit()
    return artifact


@router.get("", response_model=list[ArtifactRead])
def list_artifacts(
    project_id: str,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> list[ArtifactVersion]:
    require_project_role(session, current_user, project_id, ProjectRole.viewer)
    return list(
        session.scalars(
            select(ArtifactVersion)
            .where(ArtifactVersion.project_id == project_id)
            .order_by(ArtifactVersion.created_at.desc())
            .limit(100)
        )
    )


@router.get("/{artifact_version_id}/download")
def download_artifact(
    artifact_version_id: str,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
    storage: BlobStorage = Depends(get_blob_storage),
) -> StreamingResponse:
    artifact = session.get(ArtifactVersion, artifact_version_id)
    if not artifact:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Artifact not found")
    require_project_role(session, current_user, artifact.project_id, ProjectRole.viewer)
    stream = storage.open(artifact.blob.storage_key)
    return StreamingResponse(
        stream,
        media_type=artifact.blob.content_type or "application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{artifact.name}"'},
    )
