from datetime import datetime

from pydantic import BaseModel

from cloud_ad.models.group import GroupType


class GroupCreate(BaseModel):
    name: str
    description: str | None = None
    group_type: GroupType = GroupType.team
    parent_group_id: int | None = None


class GroupUpdate(BaseModel):
    description: str | None = None
    parent_group_id: int | None = None


class GroupMemberAdd(BaseModel):
    user_id: int


class GroupResponse(BaseModel):
    id: int
    name: str
    description: str | None
    group_type: GroupType
    parent_group_id: int | None
    created_at: datetime

    model_config = {"from_attributes": True}


class GroupSummary(BaseModel):
    id: int
    name: str
    group_type: GroupType

    model_config = {"from_attributes": True}
