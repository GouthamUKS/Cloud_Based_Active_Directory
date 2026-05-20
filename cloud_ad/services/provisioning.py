from sqlalchemy.orm import Session

from cloud_ad.models.audit import AuditEventType
from cloud_ad.models.group import Group, GroupMembership
from cloud_ad.models.role import UserRole
from cloud_ad.models.user import User
from cloud_ad.schemas.provisioning import DeprovisionRequest, DeprovisioningResult, ProvisionRequest, ProvisioningResult


class ProvisioningService:
    """Handles access provisioning and deprovisioning for users (roles + groups)."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def provision(self, data: ProvisionRequest, actor_id: int | None = None) -> ProvisioningResult:
        from cloud_ad.services.audit import AuditService

        user = self.db.get(User, data.user_id)
        if not user:
            raise ValueError(f"User {data.user_id} not found")

        roles_assigned: list[int] = []
        roles_failed: list[int] = []
        groups_joined: list[int] = []
        groups_failed: list[int] = []

        for role_id in data.role_ids:
            try:
                existing = (
                    self.db.query(UserRole)
                    .filter(UserRole.user_id == data.user_id, UserRole.role_id == role_id)
                    .first()
                )
                if existing:
                    roles_failed.append(role_id)
                    continue
                assignment = UserRole(
                    user_id=data.user_id,
                    role_id=role_id,
                    assigned_by=actor_id,
                    expires_at=data.expires_at,
                )
                self.db.add(assignment)
                roles_assigned.append(role_id)
            except Exception:
                roles_failed.append(role_id)

        for group_id in data.group_ids:
            try:
                group = self.db.get(Group, group_id)
                if not group:
                    groups_failed.append(group_id)
                    continue
                existing = (
                    self.db.query(GroupMembership)
                    .filter(
                        GroupMembership.user_id == data.user_id,
                        GroupMembership.group_id == group_id,
                    )
                    .first()
                )
                if existing:
                    groups_failed.append(group_id)
                    continue
                self.db.add(
                    GroupMembership(group_id=group_id, user_id=data.user_id, added_by=actor_id)
                )
                groups_joined.append(group_id)
            except Exception:
                groups_failed.append(group_id)

        self.db.commit()

        AuditService(self.db).log(
            event_type=AuditEventType.access_provisioned,
            actor_id=actor_id,
            target_type="user",
            target_id=data.user_id,
            details=(
                f"Provisioned roles={roles_assigned} groups={groups_joined}. "
                f"Reason: {data.reason or 'not specified'}"
            ),
        )

        return ProvisioningResult(
            user_id=data.user_id,
            roles_assigned=roles_assigned,
            groups_joined=groups_joined,
            roles_failed=roles_failed,
            groups_failed=groups_failed,
        )

    def deprovision(self, data: DeprovisionRequest, actor_id: int | None = None) -> DeprovisioningResult:
        from cloud_ad.services.audit import AuditService

        user = self.db.get(User, data.user_id)
        if not user:
            raise ValueError(f"User {data.user_id} not found")

        roles_revoked: list[int] = []
        roles_failed: list[int] = []
        groups_removed: list[int] = []
        groups_failed: list[int] = []

        for role_id in data.role_ids:
            assignment = (
                self.db.query(UserRole)
                .filter(UserRole.user_id == data.user_id, UserRole.role_id == role_id)
                .first()
            )
            if assignment:
                self.db.delete(assignment)
                roles_revoked.append(role_id)
            else:
                roles_failed.append(role_id)

        for group_id in data.group_ids:
            membership = (
                self.db.query(GroupMembership)
                .filter(
                    GroupMembership.user_id == data.user_id,
                    GroupMembership.group_id == group_id,
                )
                .first()
            )
            if membership:
                self.db.delete(membership)
                groups_removed.append(group_id)
            else:
                groups_failed.append(group_id)

        self.db.commit()

        AuditService(self.db).log(
            event_type=AuditEventType.access_deprovisioned,
            actor_id=actor_id,
            target_type="user",
            target_id=data.user_id,
            details=(
                f"Deprovisioned roles={roles_revoked} groups={groups_removed}. "
                f"Reason: {data.reason or 'not specified'}"
            ),
        )

        return DeprovisioningResult(
            user_id=data.user_id,
            roles_revoked=roles_revoked,
            groups_removed=groups_removed,
            roles_failed=roles_failed,
            groups_failed=groups_failed,
        )

    def deprovision_all(self, user_id: int, actor_id: int | None = None) -> None:
        """Remove all roles and group memberships for a user (used on deactivation)."""
        from cloud_ad.services.audit import AuditService

        self.db.query(UserRole).filter(UserRole.user_id == user_id).delete()
        self.db.query(GroupMembership).filter(GroupMembership.user_id == user_id).delete()
        self.db.commit()

        AuditService(self.db).log(
            event_type=AuditEventType.access_deprovisioned,
            actor_id=actor_id,
            target_type="user",
            target_id=user_id,
            details="All access removed (full deprovision)",
        )
