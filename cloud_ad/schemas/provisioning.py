from datetime import datetime

from pydantic import BaseModel


class ProvisionRequest(BaseModel):
    user_id: int
    role_ids: list[int] = []
    group_ids: list[int] = []
    reason: str | None = None
    expires_at: datetime | None = None


class DeprovisionRequest(BaseModel):
    user_id: int
    role_ids: list[int] = []
    group_ids: list[int] = []
    reason: str | None = None


class ProvisioningResult(BaseModel):
    user_id: int
    roles_assigned: list[int]
    groups_joined: list[int]
    roles_failed: list[int]
    groups_failed: list[int]


class DeprovisioningResult(BaseModel):
    user_id: int
    roles_revoked: list[int]
    groups_removed: list[int]
    roles_failed: list[int]
    groups_failed: list[int]
