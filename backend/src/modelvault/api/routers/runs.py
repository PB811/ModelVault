from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from modelvault.api.deps import get_current_user
from modelvault.db import get_session
from modelvault.models import ProjectRole, Run, User
from modelvault.schemas import RunCreate, RunRead
from modelvault.services.audit import record_audit
from modelvault.services.rbac import require_project_role

router = APIRouter()


@router.post("", response_model=RunRead)
def create_run(
    payload: RunCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> Run:
    require_project_role(session, current_user, payload.project_id, ProjectRole.contributor)
    run = Run(**payload.model_dump(), created_by_id=current_user.id)
    session.add(run)
    session.flush()
    record_audit(session, current_user, "run.logged", "run", run.id, {"name": run.name})
    session.commit()
    return run


@router.get("", response_model=list[RunRead])
def list_runs(
    project_id: str,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> list[Run]:
    require_project_role(session, current_user, project_id, ProjectRole.viewer)
    return list(
        session.scalars(
            select(Run).where(Run.project_id == project_id).order_by(Run.created_at.desc()).limit(100)
        )
    )
