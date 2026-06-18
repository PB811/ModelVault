from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from modelvault.api.deps import get_current_user
from modelvault.db import get_session
from modelvault.models import ApprovalStatus, PromotionRequest, User
from modelvault.schemas import PromotionDecision, PromotionRead
from modelvault.services.registry import decide_promotion

router = APIRouter()


@router.get("", response_model=list[PromotionRead])
def list_approvals(
    status: ApprovalStatus | None = None,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> list[PromotionRequest]:
    stmt = select(PromotionRequest).order_by(PromotionRequest.created_at.desc())
    if status:
        stmt = stmt.where(PromotionRequest.status == status)
    return list(session.scalars(stmt.limit(100)))


@router.post("/{request_id}/approve", response_model=PromotionRead)
def approve(
    request_id: str,
    payload: PromotionDecision,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> PromotionRequest:
    request = decide_promotion(session, current_user, request_id, True, payload.decision_note)
    session.commit()
    return request


@router.post("/{request_id}/reject", response_model=PromotionRead)
def reject(
    request_id: str,
    payload: PromotionDecision,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> PromotionRequest:
    request = decide_promotion(session, current_user, request_id, False, payload.decision_note)
    session.commit()
    return request
