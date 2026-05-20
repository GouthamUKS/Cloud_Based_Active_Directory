"""
Seed script: creates system roles, permissions, groups, and demo users.

Run with:
    python -m scripts.seed
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from cloud_ad.database import SessionLocal, init_db
from cloud_ad.models.role import Permission, Role, RolePermission
from cloud_ad.schemas.user import UserCreate
from cloud_ad.services.auth import hash_password
from cloud_ad.models.user import User, UserStatus
from cloud_ad.models.group import Group, GroupType, GroupMembership


PERMISSIONS = [
    ("users:read",       "users",        "read",    "View user accounts"),
    ("users:write",      "users",        "write",   "Create and modify user accounts"),
    ("roles:read",       "roles",        "read",    "View roles and permissions"),
    ("roles:write",      "roles",        "write",   "Assign and revoke roles"),
    ("groups:read",      "groups",       "read",    "View groups and memberships"),
    ("groups:write",     "groups",       "write",   "Manage groups and memberships"),
    ("provisioning:write", "provisioning", "write", "Provision and deprovision access"),
    ("audit:read",       "audit",        "read",    "View the audit trail"),
]

SYSTEM_ROLES = {
    "super-admin": {
        "description": "Full access to all resources",
        "permissions": [p[0] for p in PERMISSIONS],
    },
    "iam-engineer": {
        "description": "Manage users, roles, groups, and provisioning",
        "permissions": [
            "users:read", "users:write",
            "roles:read", "roles:write",
            "groups:read", "groups:write",
            "provisioning:write",
            "audit:read",
        ],
    },
    "hr-manager": {
        "description": "Create users and manage group memberships",
        "permissions": ["users:read", "users:write", "groups:read", "groups:write"],
    },
    "security-analyst": {
        "description": "Read-only access to users, roles, groups, and audit logs",
        "permissions": ["users:read", "roles:read", "groups:read", "audit:read"],
    },
    "employee": {
        "description": "Standard read-only access to directory",
        "permissions": ["users:read", "groups:read"],
    },
}

GROUPS = [
    ("Engineering",       GroupType.department, None),
    ("Human Resources",   GroupType.department, None),
    ("Security",          GroupType.department, None),
    ("Backend Team",      GroupType.team,       "Engineering"),
    ("Cloud Ops",         GroupType.team,       "Engineering"),
    ("Project Phoenix",   GroupType.project,    None),
]

DEMO_USERS = [
    {
        "username": "alice.admin",
        "email": "alice@example.com",
        "password": "Admin@1234",
        "full_name": "Alice Admin",
        "department": "Security",
        "job_title": "IAM Engineer",
        "is_admin": True,
        "roles": ["super-admin"],
        "groups": ["Security"],
    },
    {
        "username": "bob.iam",
        "email": "bob@example.com",
        "password": "BobPass@99",
        "full_name": "Bob IAM",
        "department": "Security",
        "job_title": "IAM Engineer",
        "is_admin": False,
        "roles": ["iam-engineer"],
        "groups": ["Security"],
    },
    {
        "username": "carol.hr",
        "email": "carol@example.com",
        "password": "Carol@5678",
        "full_name": "Carol HR",
        "department": "Human Resources",
        "job_title": "HR Manager",
        "is_admin": False,
        "roles": ["hr-manager"],
        "groups": ["Human Resources"],
    },
    {
        "username": "dave.analyst",
        "email": "dave@example.com",
        "password": "Dave@3456",
        "full_name": "Dave Analyst",
        "department": "Security",
        "job_title": "Security Analyst",
        "is_admin": False,
        "roles": ["security-analyst"],
        "groups": ["Security"],
    },
    {
        "username": "eve.dev",
        "email": "eve@example.com",
        "password": "EvePass@77",
        "full_name": "Eve Developer",
        "department": "Engineering",
        "job_title": "Software Engineer",
        "is_admin": False,
        "roles": ["employee"],
        "groups": ["Engineering", "Backend Team", "Project Phoenix"],
    },
    {
        "username": "frank.ops",
        "email": "frank@example.com",
        "password": "FrankPass@88",
        "full_name": "Frank Ops",
        "department": "Engineering",
        "job_title": "Cloud Engineer",
        "is_admin": False,
        "roles": ["employee"],
        "groups": ["Engineering", "Cloud Ops"],
    },
    {
        "username": "grace.suspended",
        "email": "grace@example.com",
        "password": "Grace@Pass1",
        "full_name": "Grace Suspended",
        "department": "Engineering",
        "job_title": "Former Engineer",
        "is_admin": False,
        "roles": [],
        "groups": [],
        "status": UserStatus.suspended,
    },
]


def seed() -> None:
    print("Initialising database...")
    init_db()

    db = SessionLocal()
    try:
        # Permissions
        print("Creating permissions...")
        perm_map: dict[str, Permission] = {}
        for name, resource, action, description in PERMISSIONS:
            existing = db.query(Permission).filter(Permission.name == name).first()
            if not existing:
                perm = Permission(name=name, resource=resource, action=action, description=description)
                db.add(perm)
                db.flush()
                perm_map[name] = perm
            else:
                perm_map[name] = existing
        db.commit()

        # Roles
        print("Creating system roles...")
        role_map: dict[str, Role] = {}
        for role_name, role_data in SYSTEM_ROLES.items():
            existing = db.query(Role).filter(Role.name == role_name).first()
            if not existing:
                role = Role(
                    name=role_name,
                    description=role_data["description"],
                    is_system_role=True,
                )
                db.add(role)
                db.flush()
                for perm_name in role_data["permissions"]:
                    db.add(RolePermission(role_id=role.id, permission_id=perm_map[perm_name].id))
                role_map[role_name] = role
            else:
                role_map[role_name] = existing
        db.commit()

        # Groups
        print("Creating groups...")
        group_map: dict[str, Group] = {}
        for group_name, group_type, parent_name in GROUPS:
            existing = db.query(Group).filter(Group.name == group_name).first()
            if not existing:
                parent_id = group_map[parent_name].id if parent_name else None
                group = Group(name=group_name, group_type=group_type, parent_group_id=parent_id)
                db.add(group)
                db.flush()
                group_map[group_name] = group
            else:
                group_map[group_name] = existing
        db.commit()

        # Users
        print("Creating demo users...")
        from cloud_ad.models.role import UserRole
        for user_data in DEMO_USERS:
            existing = db.query(User).filter(User.username == user_data["username"]).first()
            if existing:
                continue

            user = User(
                username=user_data["username"],
                email=user_data["email"],
                hashed_password=hash_password(user_data["password"]),
                full_name=user_data["full_name"],
                department=user_data.get("department"),
                job_title=user_data.get("job_title"),
                is_admin=user_data.get("is_admin", False),
                status=user_data.get("status", UserStatus.active),
            )
            db.add(user)
            db.flush()

            for role_name in user_data.get("roles", []):
                db.add(UserRole(user_id=user.id, role_id=role_map[role_name].id))

            for group_name in user_data.get("groups", []):
                db.add(GroupMembership(group_id=group_map[group_name].id, user_id=user.id))

        db.commit()
        print("Seed complete.")
        print("\nDemo credentials:")
        print("  alice.admin / Admin@1234   (super-admin, is_admin=True)")
        print("  bob.iam     / BobPass@99   (iam-engineer)")
        print("  carol.hr    / Carol@5678   (hr-manager)")
        print("  dave.analyst/ Dave@3456    (security-analyst, read-only)")
        print("  eve.dev     / EvePass@77   (employee)")

    finally:
        db.close()


if __name__ == "__main__":
    seed()
