import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from cloud_ad.database import Base, get_db
from cloud_ad.main import app
from cloud_ad.models.role import Permission, Role, RolePermission, UserRole
from cloud_ad.models.group import Group, GroupType
from cloud_ad.models.user import User, UserStatus
from cloud_ad.services.auth import hash_password

TEST_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db():
    Base.metadata.create_all(bind=engine)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db):
    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def permissions(db) -> dict:
    perms = {}
    definitions = [
        ("users:read",        "users",        "read"),
        ("users:write",       "users",        "write"),
        ("roles:read",        "roles",        "read"),
        ("roles:write",       "roles",        "write"),
        ("groups:read",       "groups",       "read"),
        ("groups:write",      "groups",       "write"),
        ("provisioning:write","provisioning", "write"),
        ("audit:read",        "audit",        "read"),
    ]
    for name, resource, action in definitions:
        p = Permission(name=name, resource=resource, action=action)
        db.add(p)
    db.commit()
    for p in db.query(Permission).all():
        perms[p.name] = p
    return perms


@pytest.fixture
def admin_role(db, permissions) -> Role:
    role = Role(name="super-admin", is_system_role=True)
    db.add(role)
    db.flush()
    for perm in permissions.values():
        db.add(RolePermission(role_id=role.id, permission_id=perm.id))
    db.commit()
    db.refresh(role)
    return role


@pytest.fixture
def admin_user(db, admin_role) -> User:
    user = User(
        username="admin",
        email="admin@test.com",
        hashed_password=hash_password("Admin@1234"),
        full_name="Test Admin",
        status=UserStatus.active,
        is_admin=True,
    )
    db.add(user)
    db.flush()
    db.add(UserRole(user_id=user.id, role_id=admin_role.id))
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def admin_token(client, admin_user) -> str:
    resp = client.post("/api/v1/auth/login", json={"username": "admin", "password": "Admin@1234"})
    assert resp.status_code == 200
    return resp.json()["access_token"]


@pytest.fixture
def auth_headers(admin_token) -> dict:
    return {"Authorization": f"Bearer {admin_token}"}


@pytest.fixture
def regular_user(db) -> User:
    user = User(
        username="regular",
        email="regular@test.com",
        hashed_password=hash_password("Regular@1"),
        full_name="Regular User",
        status=UserStatus.active,
        is_admin=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
