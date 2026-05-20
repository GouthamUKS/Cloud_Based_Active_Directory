import pytest


def test_list_roles(client, auth_headers, admin_role):
    resp = client.get("/api/v1/roles", headers=auth_headers)
    assert resp.status_code == 200
    names = [r["name"] for r in resp.json()]
    assert "super-admin" in names


def test_create_role(client, auth_headers, permissions):
    resp = client.post(
        "/api/v1/roles",
        json={"name": "viewer", "description": "Read only", "permission_ids": [permissions["users:read"].id]},
        headers=auth_headers,
    )
    assert resp.status_code == 201
    assert resp.json()["name"] == "viewer"


def test_create_duplicate_role(client, auth_headers, admin_role):
    resp = client.post(
        "/api/v1/roles",
        json={"name": "super-admin", "description": "Duplicate"},
        headers=auth_headers,
    )
    assert resp.status_code == 409


def test_assign_and_revoke_role(client, auth_headers, db, permissions):
    from cloud_ad.models.role import Role, RolePermission
    from cloud_ad.models.user import User, UserStatus
    from cloud_ad.services.auth import hash_password

    role = Role(name="test-role")
    db.add(role)
    db.flush()
    db.add(RolePermission(role_id=role.id, permission_id=permissions["users:read"].id))
    db.commit()

    user = User(
        username="rbactest",
        email="rbactest@test.com",
        hashed_password=hash_password("Pass@1234"),
        full_name="RBAC Test",
        status=UserStatus.active,
    )
    db.add(user)
    db.commit()

    assign = client.post(
        "/api/v1/roles/assign",
        json={"user_id": user.id, "role_id": role.id},
        headers=auth_headers,
    )
    assert assign.status_code == 201

    perms = client.get(f"/api/v1/roles/user/{user.id}/permissions", headers=auth_headers)
    assert "users:read" in perms.json()

    revoke = client.post(
        "/api/v1/roles/revoke",
        json={"user_id": user.id, "role_id": role.id},
        headers=auth_headers,
    )
    assert revoke.status_code == 200

    perms_after = client.get(f"/api/v1/roles/user/{user.id}/permissions", headers=auth_headers)
    assert "users:read" not in perms_after.json()


def test_assign_role_twice_fails(client, auth_headers, db, permissions):
    from cloud_ad.models.role import Role, RolePermission
    from cloud_ad.models.user import User, UserStatus
    from cloud_ad.services.auth import hash_password

    role = Role(name="double-role")
    db.add(role)
    db.commit()

    user = User(
        username="double",
        email="double@test.com",
        hashed_password=hash_password("Pass@1234"),
        full_name="Double",
        status=UserStatus.active,
    )
    db.add(user)
    db.commit()

    client.post("/api/v1/roles/assign", json={"user_id": user.id, "role_id": role.id}, headers=auth_headers)
    resp = client.post("/api/v1/roles/assign", json={"user_id": user.id, "role_id": role.id}, headers=auth_headers)
    assert resp.status_code == 400


def test_permission_denied_without_role(client, db, regular_user):
    login = client.post("/api/v1/auth/login", json={"username": "regular", "password": "Regular@1"})
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    resp = client.get("/api/v1/users", headers=headers)
    assert resp.status_code == 403
