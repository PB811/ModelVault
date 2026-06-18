from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from modelvault.api.deps import get_current_user
from modelvault.db import get_session
from modelvault.models import OrgMember, OrgRole, Organization, User
from modelvault.schemas import BootstrapRequest, LoginRequest, OrgRead, TokenResponse, UserRead
from modelvault.security import create_access_token, hash_password, verify_password
from modelvault.services.audit import record_audit

router = APIRouter()


@router.post("/bootstrap", response_model=TokenResponse)
def bootstrap(payload: BootstrapRequest, session: Session = Depends(get_session)) -> TokenResponse:
    existing_user = session.scalar(select(User).where(User.email == payload.email))
    if existing_user:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Bootstrap user exists")
    existing_org = session.scalar(select(Organization).where(Organization.slug == payload.org_slug))
    if existing_org:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Organization exists")

    user = User(email=payload.email, name=payload.name, password_hash=hash_password(payload.password))
    org = Organization(name=payload.org_name, slug=payload.org_slug)
    session.add_all([user, org])
    session.flush()
    session.add(OrgMember(organization_id=org.id, user_id=user.id, role=OrgRole.owner))
    record_audit(session, user, "auth.bootstrap", "organization", org.id, {"email": user.email})
    session.commit()
    return TokenResponse(access_token=create_access_token(user.id))


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, session: Session = Depends(get_session)) -> TokenResponse:
    user = session.scalar(select(User).where(User.email == payload.email))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return TokenResponse(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserRead)
def me(current_user: User = Depends(get_current_user)) -> User:
    return current_user


@router.get("/orgs", response_model=list[OrgRead])
def my_orgs(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> list[Organization]:
    return list(
        session.scalars(
            select(Organization)
            .join(OrgMember)
            .where(OrgMember.user_id == current_user.id)
            .order_by(Organization.created_at.desc())
        )
    )
