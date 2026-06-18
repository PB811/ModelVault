from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from modelvault.api.deps import get_current_user
from modelvault.db import get_session
from modelvault.models import ModelPackage, ModelVersion, ProjectRole, User
from modelvault.schemas import ModelRegisterRequest, ModelVersionRead, PromotionRead, PromotionRequestCreate
from modelvault.services.rbac import require_project_role
from modelvault.services.registry import register_model_version, request_promotion

router = APIRouter()


@router.post("/register", response_model=ModelVersionRead)
def register_model(
    payload: ModelRegisterRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> ModelVersion:
    model_version = register_model_version(
        session,
        current_user,
        payload.project_id,
        payload.model_name,
        payload.artifact_version_id,
        payload.notes,
    )
    session.commit()
    return model_version


@router.get("", response_model=list[ModelVersionRead])
def list_model_versions(
    project_id: str,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> list[ModelVersion]:
    require_project_role(session, current_user, project_id, ProjectRole.viewer)
    return list(
        session.scalars(
            select(ModelVersion)
            .join(ModelPackage)
            .where(ModelPackage.project_id == project_id)
            .order_by(ModelVersion.created_at.desc())
        )
    )


@router.post("/promotion-requests", response_model=PromotionRead)
def create_promotion_request(
    payload: PromotionRequestCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> PromotionRead:
    request = request_promotion(
        session,
        current_user,
        payload.model_version_id,
        payload.requested_stage,
        payload.reason,
    )
    session.commit()
    return request
