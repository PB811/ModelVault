from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from modelvault.models import ApprovalStatus, ModelStage, OrgRole, ProjectRole


class BootstrapRequest(BaseModel):
    org_name: str = "Demo Org"
    org_slug: str = "demo"
    name: str = "ModelVault Admin"
    email: EmailStr
    password: str = Field(min_length=8)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: EmailStr
    name: str
    created_at: datetime


class ProjectCreate(BaseModel):
    organization_id: str
    name: str
    slug: str
    description: str | None = None


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    name: str
    slug: str
    description: str | None
    created_at: datetime


class ProjectMemberCreate(BaseModel):
    user_id: str
    role: ProjectRole


class RunCreate(BaseModel):
    project_id: str
    name: str
    framework: str = "unknown"
    git_commit: str | None = None
    params: dict[str, Any] = Field(default_factory=dict)
    metrics: dict[str, Any] = Field(default_factory=dict)
    status: str = "completed"


class RunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    created_by_id: str
    name: str
    framework: str
    git_commit: str | None
    params: dict[str, Any]
    metrics: dict[str, Any]
    status: str
    created_at: datetime


class ArtifactRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    run_id: str | None
    blob_sha256: str
    name: str
    artifact_type: str
    version: int
    tags: list[str]
    metadata_: dict[str, Any]
    created_by_id: str
    created_at: datetime


class ModelRegisterRequest(BaseModel):
    project_id: str
    model_name: str
    artifact_version_id: str
    notes: str | None = None


class ModelVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    model_package_id: str
    artifact_version_id: str
    version: int
    stage: ModelStage
    notes: str | None
    created_by_id: str
    created_at: datetime


class PromotionRequestCreate(BaseModel):
    model_version_id: str
    requested_stage: ModelStage
    reason: str | None = None


class PromotionDecision(BaseModel):
    decision_note: str | None = None


class PromotionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    model_version_id: str
    requested_stage: ModelStage
    status: ApprovalStatus
    reason: str | None
    requested_by_id: str
    decided_by_id: str | None
    decision_note: str | None
    created_at: datetime
    decided_at: datetime | None


class AuditRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    actor_id: str | None
    action: str
    resource_type: str
    resource_id: str
    details: dict[str, Any]
    created_at: datetime


class OrgRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    slug: str
    created_at: datetime


class MembershipRead(BaseModel):
    user_id: str
    org_role: OrgRole | None = None
    project_role: ProjectRole | None = None
