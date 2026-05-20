from datetime import datetime

from sqlalchemy.orm import Session

from cloud_ad.models.audit import AuditEventType
from cloud_ad.models.role import Permission, Role, RolePermission, UserRole
from cloud_ad.models.user import User
from cloud_ad.schemas.role import PermissionCreate, RoleAssignRequest, RoleCreate, RoleRevokeRequest, RoleUpdate


class RBACService:
    """Role-Based Access Control: manages roles, permissions, and least-privilege assignments."""

    def __init__(self, db: Session) -> None:
        self.db = db

    # --- Permissions ---

    def create_permission(self, data: PermissionCreate) -> Permission:
        if self.db.query(Permission).filter(Permission.name == data.name).first():
            raise ValueError(f"Permission '{data.name}' already exists")
        perm = Permission(**data.model_dump())
        self.db.add(perm)
        self.db.commit()
        self.db.refresh(perm)
        return perm

    def get_permission(self, permission_id: int) -> Permission:
        perm = self.db.get(Permission, permission_id)
        if not perm:
            raise ValueError(f"Permission {permission_id} not found")
        return perm

    def list_permissions(self) -> list[Permission]:
        return self.db.query(Permission).all()

    # --- Roles ---

    def create_role(self, data: RoleCreate, is_system_role: bool = False) -> Role:
        from cloud_ad.services.audit import AuditService

        if self.db.query(Role).filter(Role.name == data.name).first():
            raise ValueError(f"Role '{data.name}' already exists")

        role = Role(name=data.name, description=data.description, is_system_role=is_system_role)
        self.db.add(role)
        self.db.flush()

        for perm_id in data.permission_ids:
            perm = self.get_permission(perm_id)
            self.db.add(RolePermission(role_id=role.id, permission_id=perm.id))

        self.db.commit()
        self.db.refresh(role)

        AuditService(self.db).log(
            event_type=AuditEventType.role_created,
            target_type="role",
            target_id=role.id,
            details=f"Role '{role.name}' created with {len(data.permission_ids)} permissions",
        )
        return role

    def get_role(self, role_id: int) -> Role:
        role = self.db.get(Role, role_id)
        if not role:
            raise ValueError(f"Role {role_id} not found")
        return role

    def list_roles(self) -> list[Role]:
        return self.db.query(Role).all()

    def update_role(self, role_id: int, data: RoleUpdate) -> Role:
        role = self.get_role(role_id)
        if role.is_system_role:
            raise ValueError("System roles cannot be modified")

        if data.description is not None:
            role.description = data.description

        if data.permission_ids is not None:
            self.db.query(RolePermission).filter(RolePermission.role_id == role.id).delete()
            for perm_id in data.permission_ids:
                perm = self.get_permission(perm_id)
                self.db.add(RolePermission(role_id=role.id, permission_id=perm.id))

        self.db.commit()
        self.db.refresh(role)
        return role

    # --- Assignments ---

    def assign_role(self, data: RoleAssignRequest, actor_id: int | None = None) -> UserRole:
        from cloud_ad.services.audit import AuditService

        user = self.db.get(User, data.user_id)
        if not user:
            raise ValueError(f"User {data.user_id} not found")

        role = self.get_role(data.role_id)

        existing = (
            self.db.query(UserRole)
            .filter(UserRole.user_id == data.user_id, UserRole.role_id == data.role_id)
            .first()
        )
        if existing:
            raise ValueError(f"User already has role '{role.name}'")

        assignment = UserRole(
            user_id=data.user_id,
            role_id=data.role_id,
            assigned_by=actor_id,
            expires_at=data.expires_at,
        )
        self.db.add(assignment)
        self.db.commit()
        self.db.refresh(assignment)

        AuditService(self.db).log(
            event_type=AuditEventType.role_assigned,
            actor_id=actor_id,
            target_type="user",
            target_id=data.user_id,
            details=f"Role '{role.name}' assigned",
        )
        return assignment

    def revoke_role(self, data: RoleRevokeRequest, actor_id: int | None = None) -> None:
        from cloud_ad.services.audit import AuditService

        assignment = (
            self.db.query(UserRole)
            .filter(UserRole.user_id == data.user_id, UserRole.role_id == data.role_id)
            .first()
        )
        if not assignment:
            raise ValueError("User does not have this role")

        role = self.get_role(data.role_id)
        self.db.delete(assignment)
        self.db.commit()

        AuditService(self.db).log(
            event_type=AuditEventType.role_revoked,
            actor_id=actor_id,
            target_type="user",
            target_id=data.user_id,
            details=f"Role '{role.name}' revoked",
        )

    def get_user_permissions(self, user_id: int) -> set[str]:
        """Returns the set of permission names for a user across all active, non-expired roles."""
        now = datetime.now()
        user_roles = (
            self.db.query(UserRole)
            .filter(
                UserRole.user_id == user_id,
                (UserRole.expires_at == None) | (UserRole.expires_at > now),  # noqa: E711
            )
            .all()
        )

        permissions: set[str] = set()
        for ur in user_roles:
            for perm in ur.role.permissions:
                permissions.add(perm.name)

        return permissions

    def has_permission(self, user_id: int, permission_name: str) -> bool:
        return permission_name in self.get_user_permissions(user_id)

    def get_user_roles(self, user_id: int) -> list[UserRole]:
        return self.db.query(UserRole).filter(UserRole.user_id == user_id).all()
