from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from modelvault.api.deps import get_current_user
from modelvault.db import get_session
from modelvault.models import AuditEvent, User
from modelvault.schemas import AuditRead

router = APIRouter()


@router.get("", response_model=list[AuditRead])
def list_audit(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> list[AuditEvent]:
    return list(session.scalars(select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(100)))
