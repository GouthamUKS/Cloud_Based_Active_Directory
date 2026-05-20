from sqlalchemy.orm import Session

from cloud_ad.models.audit import AuditEventType
from cloud_ad.models.group import Group, GroupMembership
from cloud_ad.schemas.group import GroupCreate, GroupMemberAdd, GroupUpdate


class DirectoryService:
    """Manages groups and group memberships for directory services."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create_group(self, data: GroupCreate, actor_id: int | None = None) -> Group:
        from cloud_ad.services.audit import AuditService

        if self.db.query(Group).filter(Group.name == data.name).first():
            raise ValueError(f"Group '{data.name}' already exists")

        if data.parent_group_id:
            parent = self.db.get(Group, data.parent_group_id)
            if not parent:
                raise ValueError(f"Parent group {data.parent_group_id} not found")

        group = Group(**data.model_dump())
        self.db.add(group)
        self.db.commit()
        self.db.refresh(group)

        AuditService(self.db).log(
            event_type=AuditEventType.group_created,
            actor_id=actor_id,
            target_type="group",
            target_id=group.id,
            details=f"Group '{group.name}' ({group.group_type}) created",
        )
        return group

    def get_group(self, group_id: int) -> Group:
        group = self.db.get(Group, group_id)
        if not group:
            raise ValueError(f"Group {group_id} not found")
        return group

    def list_groups(self) -> list[Group]:
        return self.db.query(Group).all()

    def update_group(self, group_id: int, data: GroupUpdate) -> Group:
        group = self.get_group(group_id)
        changes = data.model_dump(exclude_none=True)
        for field, value in changes.items():
            setattr(group, field, value)
        self.db.commit()
        self.db.refresh(group)
        return group

    def add_member(self, group_id: int, data: GroupMemberAdd, actor_id: int | None = None) -> GroupMembership:
        from cloud_ad.services.audit import AuditService

        group = self.get_group(group_id)

        existing = (
            self.db.query(GroupMembership)
            .filter(
                GroupMembership.group_id == group_id,
                GroupMembership.user_id == data.user_id,
            )
            .first()
        )
        if existing:
            raise ValueError(f"User {data.user_id} is already a member of '{group.name}'")

        membership = GroupMembership(
            group_id=group_id, user_id=data.user_id, added_by=actor_id
        )
        self.db.add(membership)
        self.db.commit()
        self.db.refresh(membership)

        AuditService(self.db).log(
            event_type=AuditEventType.group_member_added,
            actor_id=actor_id,
            target_type="group",
            target_id=group_id,
            details=f"User {data.user_id} added to '{group.name}'",
        )
        return membership

    def remove_member(self, group_id: int, user_id: int, actor_id: int | None = None) -> None:
        from cloud_ad.services.audit import AuditService

        group = self.get_group(group_id)
        membership = (
            self.db.query(GroupMembership)
            .filter(
                GroupMembership.group_id == group_id,
                GroupMembership.user_id == user_id,
            )
            .first()
        )
        if not membership:
            raise ValueError(f"User {user_id} is not a member of '{group.name}'")

        self.db.delete(membership)
        self.db.commit()

        AuditService(self.db).log(
            event_type=AuditEventType.group_member_removed,
            actor_id=actor_id,
            target_type="group",
            target_id=group_id,
            details=f"User {user_id} removed from '{group.name}'",
        )

    def list_members(self, group_id: int) -> list[GroupMembership]:
        self.get_group(group_id)
        return (
            self.db.query(GroupMembership)
            .filter(GroupMembership.group_id == group_id)
            .all()
        )

    def get_user_groups(self, user_id: int) -> list[Group]:
        memberships = (
            self.db.query(GroupMembership)
            .filter(GroupMembership.user_id == user_id)
            .all()
        )
        return [m.group for m in memberships]
