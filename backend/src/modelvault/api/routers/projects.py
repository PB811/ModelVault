from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from modelvault.api.deps import get_current_user
from modelvault.db import get_session
from modelvault.models import Project, ProjectMember, ProjectRole, User
from modelvault.schemas import ProjectCreate, ProjectMemberCreate, ProjectRead
from modelvault.services.audit import record_audit
from modelvault.services.rbac import require_org_role, require_project_role
from modelvault.models import OrgRole

router = APIRouter()


@router.post("", response_model=ProjectRead)
def create_project(
    payload: ProjectCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> Project:
    require_org_role(session, current_user, payload.organization_id, OrgRole.admin)
    project = Project(
        organization_id=payload.organization_id,
        name=payload.name,
        slug=payload.slug,
        description=payload.description,
    )
    session.add(project)
    session.flush()
    session.add(
        ProjectMember(
            project_id=project.id,
            user_id=current_user.id,
            role=ProjectRole.maintainer,
        )
    )
    record_audit(session, current_user, "project.created", "project", project.id, {"slug": project.slug})
    session.commit()
    return project


@router.get("", response_model=list[ProjectRead])
def list_projects(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> list[Project]:
    return list(
        session.scalars(
            select(Project)
            .join(ProjectMember, ProjectMember.project_id == Project.id, isouter=True)
            .where((ProjectMember.user_id == current_user.id))
            .order_by(Project.created_at.desc())
        )
    )


@router.post("/{project_id}/members")
def add_project_member(
    project_id: str,
    payload: ProjectMemberCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> dict[str, str]:
    require_project_role(session, current_user, project_id, ProjectRole.maintainer)
    member = ProjectMember(project_id=project_id, user_id=payload.user_id, role=payload.role)
    session.add(member)
    record_audit(
        session,
        current_user,
        "project.member_added",
        "project",
        project_id,
        {"user_id": payload.user_id, "role": payload.role},
    )
    session.commit()
    return {"status": "added"}
