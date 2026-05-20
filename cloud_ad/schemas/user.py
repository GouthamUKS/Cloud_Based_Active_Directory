from datetime import datetime

from pydantic import BaseModel, EmailStr, field_validator

from cloud_ad.models.user import UserStatus


class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    full_name: str
    department: str | None = None
    job_title: str | None = None
    is_admin: bool = False

    @field_validator("username")
    @classmethod
    def username_alphanumeric(cls, v: str) -> str:
        v = v.strip()
        if not v.replace("_", "").replace("-", "").replace(".", "").isalnum():
            raise ValueError("Username may only contain letters, numbers, hyphens, underscores, and dots")
        if len(v) < 3 or len(v) > 64:
            raise ValueError("Username must be between 3 and 64 characters")
        return v.lower()

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v


class UserUpdate(BaseModel):
    full_name: str | None = None
    email: EmailStr | None = None
    department: str | None = None
    job_title: str | None = None


class UserStatusUpdate(BaseModel):
    status: UserStatus
    reason: str | None = None


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    full_name: str
    department: str | None
    job_title: str | None
    status: UserStatus
    is_admin: bool
    created_at: datetime
    updated_at: datetime
    last_login: datetime | None

    model_config = {"from_attributes": True}


class UserSummary(BaseModel):
    id: int
    username: str
    full_name: str
    email: str
    status: UserStatus
    department: str | None

    model_config = {"from_attributes": True}
