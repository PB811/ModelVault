from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from modelvault.models import (
    ApprovalStatus,
    ArtifactVersion,
    ModelPackage,
    ModelStage,
    ModelVersion,
    ProjectRole,
    PromotionRequest,
    User,
)
from modelvault.services.audit import record_audit
from modelvault.services.rbac import require_project_role


def register_model_version(
    session: Session,
    user: User,
    project_id: str,
    model_name: str,
    artifact_version_id: str,
    notes: str | None,
) -> ModelVersion:
    require_project_role(session, user, project_id, ProjectRole.contributor)
    artifact = session.get(ArtifactVersion, artifact_version_id)
    if not artifact or artifact.project_id != project_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Artifact version not found")

    package = session.scalar(
        select(ModelPackage).where(
            ModelPackage.project_id == project_id,
            ModelPackage.name == model_name,
        )
    )
    if not package:
        package = ModelPackage(project_id=project_id, name=model_name)
        session.add(package)
        session.flush()

    current_version = session.scalar(
        select(func.max(ModelVersion.version)).where(ModelVersion.model_package_id == package.id)
    )
    model_version = ModelVersion(
        model_package_id=package.id,
        artifact_version_id=artifact_version_id,
        version=(current_version or 0) + 1,
        stage=ModelStage.candidate,
        notes=notes,
        created_by_id=user.id,
    )
    session.add(model_version)
    session.flush()
    record_audit(
        session,
        user,
        "model.registered",
        "model_version",
        model_version.id,
        {"model_name": model_name, "version": model_version.version},
    )
    return model_version


def request_promotion(
    session: Session,
    user: User,
    model_version_id: str,
    requested_stage: ModelStage,
    reason: str | None,
) -> PromotionRequest:
    model_version = session.get(ModelVersion, model_version_id)
    if not model_version:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Model version not found")
    artifact = session.get(ArtifactVersion, model_version.artifact_version_id)
    require_project_role(session, user, artifact.project_id, ProjectRole.contributor)

    request = PromotionRequest(
        model_version_id=model_version_id,
        requested_stage=requested_stage,
        reason=reason,
        requested_by_id=user.id,
    )
    session.add(request)
    session.flush()
    record_audit(
        session,
        user,
        "promotion.requested",
        "promotion_request",
        request.id,
        {"model_version_id": model_version_id, "requested_stage": requested_stage},
    )
    return request


def decide_promotion(
    session: Session,
    user: User,
    request_id: str,
    approved: bool,
    decision_note: str | None,
) -> PromotionRequest:
    request = session.get(PromotionRequest, request_id)
    if not request:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Promotion request not found")
    if request.status != ApprovalStatus.pending:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Request already decided")

    model_version = session.get(ModelVersion, request.model_version_id)
    artifact = session.get(ArtifactVersion, model_version.artifact_version_id)
    require_project_role(session, user, artifact.project_id, ProjectRole.maintainer)

    request.status = ApprovalStatus.approved if approved else ApprovalStatus.rejected
    request.decided_by_id = user.id
    request.decision_note = decision_note
    request.decided_at = datetime.utcnow()
    if approved:
        model_version.stage = request.requested_stage

    record_audit(
        session,
        user,
        "promotion.approved" if approved else "promotion.rejected",
        "promotion_request",
        request.id,
        {"model_version_id": model_version.id, "stage": request.requested_stage},
    )
    return request
