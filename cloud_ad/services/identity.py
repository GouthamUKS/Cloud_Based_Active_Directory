from datetime import UTC, datetime

from sqlalchemy.orm import Session

from cloud_ad.models.audit import AuditEventType
from cloud_ad.models.user import User, UserStatus
from cloud_ad.schemas.user import UserCreate, UserStatusUpdate, UserUpdate
from cloud_ad.services.auth import hash_password


class IdentityService:
    """Manages the full identity lifecycle: create, read, update, suspend, activate, deactivate."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create_user(self, data: UserCreate, actor_id: int | None = None) -> User:
        from cloud_ad.services.audit import AuditService

        if self.db.query(User).filter(User.username == data.username).first():
            raise ValueError(f"Username '{data.username}' is already taken")
        if self.db.query(User).filter(User.email == data.email).first():
            raise ValueError(f"Email '{data.email}' is already registered")

        user = User(
            username=data.username,
            email=data.email,
            hashed_password=hash_password(data.password),
            full_name=data.full_name,
            department=data.department,
            job_title=data.job_title,
            status=UserStatus.active,
            is_admin=data.is_admin,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)

        AuditService(self.db).log(
            event_type=AuditEventType.user_created,
            actor_id=actor_id,
            target_type="user",
            target_id=user.id,
            details=f"User '{user.username}' created",
        )
        return user

    def get_user(self, user_id: int) -> User:
        user = self.db.get(User, user_id)
        if not user:
            raise ValueError(f"User {user_id} not found")
        return user

    def get_user_by_username(self, username: str) -> User:
        user = self.db.query(User).filter(User.username == username.lower()).first()
        if not user:
            raise ValueError(f"User '{username}' not found")
        return user

    def list_users(
        self,
        status: UserStatus | None = None,
        department: str | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[User]:
        query = self.db.query(User)
        if status:
            query = query.filter(User.status == status)
        if department:
            query = query.filter(User.department == department)
        return query.offset(skip).limit(limit).all()

    def update_user(self, user_id: int, data: UserUpdate, actor_id: int | None = None) -> User:
        from cloud_ad.services.audit import AuditService

        user = self.get_user(user_id)
        changes = data.model_dump(exclude_none=True)

        if "email" in changes and changes["email"] != user.email:
            if self.db.query(User).filter(User.email == changes["email"]).first():
                raise ValueError(f"Email '{changes['email']}' is already in use")

        for field, value in changes.items():
            setattr(user, field, value)

        user.updated_at = datetime.now(UTC)
        self.db.commit()
        self.db.refresh(user)

        AuditService(self.db).log(
            event_type=AuditEventType.user_updated,
            actor_id=actor_id,
            target_type="user",
            target_id=user.id,
            details=f"Fields updated: {', '.join(changes.keys())}",
        )
        return user

    def set_status(self, user_id: int, data: UserStatusUpdate, actor_id: int | None = None) -> User:
        from cloud_ad.services.audit import AuditService

        user = self.get_user(user_id)

        if user.status == data.status:
            return user

        event_map = {
            UserStatus.suspended: AuditEventType.user_suspended,
            UserStatus.active: AuditEventType.user_activated,
            UserStatus.deactivated: AuditEventType.user_deactivated,
        }

        user.status = data.status
        user.updated_at = datetime.now(UTC)
        self.db.commit()
        self.db.refresh(user)

        event = event_map.get(data.status, AuditEventType.user_updated)
        AuditService(self.db).log(
            event_type=event,
            actor_id=actor_id,
            target_type="user",
            target_id=user.id,
            details=data.reason or f"Status changed to {data.status.value}",
        )
        return user

    def delete_user(self, user_id: int, actor_id: int | None = None) -> None:
        from cloud_ad.services.audit import AuditService

        user = self.get_user(user_id)
        username = user.username

        AuditService(self.db).log(
            event_type=AuditEventType.user_deleted,
            actor_id=actor_id,
            target_type="user",
            target_id=user_id,
            details=f"User '{username}' permanently deleted",
        )

        self.db.delete(user)
        self.db.commit()
