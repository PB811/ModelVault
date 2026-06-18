from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from modelvault.models import OrgMember, OrgRole, Project, ProjectMember, ProjectRole, User

ORG_RANK = {OrgRole.member: 1, OrgRole.admin: 2, OrgRole.owner: 3}
PROJECT_RANK = {ProjectRole.viewer: 1, ProjectRole.contributor: 2, ProjectRole.maintainer: 3}


def require_org_role(
    session: Session,
    user: User,
    organization_id: str,
    minimum: OrgRole,
) -> OrgMember:
    membership = session.scalar(
        select(OrgMember).where(
            OrgMember.user_id == user.id,
            OrgMember.organization_id == organization_id,
        )
    )
    if not membership or ORG_RANK[membership.role] < ORG_RANK[minimum]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient org role")
    return membership


def require_project_role(
    session: Session,
    user: User,
    project_id: str,
    minimum: ProjectRole,
) -> ProjectMember:
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    org_membership = session.scalar(
        select(OrgMember).where(
            OrgMember.user_id == user.id,
            OrgMember.organization_id == project.organization_id,
        )
    )
    if org_membership and org_membership.role in {OrgRole.owner, OrgRole.admin}:
        return ProjectMember(project_id=project_id, user_id=user.id, role=ProjectRole.maintainer)

    membership = session.scalar(
        select(ProjectMember).where(
            ProjectMember.user_id == user.id,
            ProjectMember.project_id == project_id,
        )
    )
    if not membership or PROJECT_RANK[membership.role] < PROJECT_RANK[minimum]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient project role")
    return membership
