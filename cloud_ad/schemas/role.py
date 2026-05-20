from datetime import datetime

from pydantic import BaseModel


class PermissionCreate(BaseModel):
    name: str
    resource: str
    action: str
    description: str | None = None


class PermissionResponse(BaseModel):
    id: int
    name: str
    resource: str
    action: str
    description: str | None

    model_config = {"from_attributes": True}


class RoleCreate(BaseModel):
    name: str
    description: str | None = None
    permission_ids: list[int] = []


class RoleUpdate(BaseModel):
    description: str | None = None
    permission_ids: list[int] | None = None


class RoleResponse(BaseModel):
    id: int
    name: str
    description: str | None
    is_system_role: bool
    created_at: datetime
    permissions: list[PermissionResponse] = []

    model_config = {"from_attributes": True}


class RoleSummary(BaseModel):
    id: int
    name: str
    description: str | None
    is_system_role: bool

    model_config = {"from_attributes": True}


class RoleAssignRequest(BaseModel):
    user_id: int
    role_id: int
    expires_at: datetime | None = None


class RoleRevokeRequest(BaseModel):
    user_id: int
    role_id: int
