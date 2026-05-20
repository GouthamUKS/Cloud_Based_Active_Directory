import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from cloud_ad.database import Base


class AuditEventType(str, enum.Enum):
    user_created = "user_created"
    user_updated = "user_updated"
    user_suspended = "user_suspended"
    user_activated = "user_activated"
    user_deactivated = "user_deactivated"
    user_deleted = "user_deleted"
    password_changed = "password_changed"
    login_success = "login_success"
    login_failed = "login_failed"
    logout = "logout"
    role_created = "role_created"
    role_assigned = "role_assigned"
    role_revoked = "role_revoked"
    group_created = "group_created"
    group_member_added = "group_member_added"
    group_member_removed = "group_member_removed"
    access_provisioned = "access_provisioned"
    access_deprovisioned = "access_deprovisioned"
    permission_denied = "permission_denied"


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    event_type: Mapped[AuditEventType] = mapped_column(Enum(AuditEventType), nullable=False, index=True)
    actor_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    target_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    target_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )

    actor: Mapped["User | None"] = relationship(  # type: ignore[name-defined]  # noqa: F821
        "User", foreign_keys=[actor_id], back_populates="audit_logs"
    )

    def __repr__(self) -> str:
        return f"<AuditLog {self.event_type} actor={self.actor_id} at {self.timestamp}>"
