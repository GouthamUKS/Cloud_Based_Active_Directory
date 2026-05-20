import pytest


def _create_test_user(client, auth_headers, username: str) -> dict:
    resp = client.post(
        "/api/v1/users",
        json={
            "username": username,
            "email": f"{username}@test.com",
            "password": "Pass@1234",
            "full_name": username.capitalize(),
        },
        headers=auth_headers,
    )
    assert resp.status_code == 201
    return resp.json()


def _create_test_role(db) -> int:
    from cloud_ad.models.role import Role
    role = Role(name=f"prov-role-{id(db)}")
    db.add(role)
    db.commit()
    db.refresh(role)
    return role.id


def _create_test_group(db) -> int:
    from cloud_ad.models.group import Group, GroupType
    group = Group(name=f"prov-group-{id(db)}", group_type=GroupType.team)
    db.add(group)
    db.commit()
    db.refresh(group)
    return group.id


def test_provision_roles_and_groups(client, auth_headers, db):
    user = _create_test_user(client, auth_headers, "provtest1")
    role_id = _create_test_role(db)
    group_id = _create_test_group(db)

    resp = client.post(
        "/api/v1/provisioning/provision",
        json={
            "user_id": user["id"],
            "role_ids": [role_id],
            "group_ids": [group_id],
            "reason": "New hire onboarding",
        },
        headers=auth_headers,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert role_id in data["roles_assigned"]
    assert group_id in data["groups_joined"]
    assert data["roles_failed"] == []
    assert data["groups_failed"] == []


def test_provision_already_assigned(client, auth_headers, db):
    user = _create_test_user(client, auth_headers, "provtest2")
    role_id = _create_test_role(db)

    client.post(
        "/api/v1/provisioning/provision",
        json={"user_id": user["id"], "role_ids": [role_id], "group_ids": []},
        headers=auth_headers,
    )
    resp = client.post(
        "/api/v1/provisioning/provision",
        json={"user_id": user["id"], "role_ids": [role_id], "group_ids": []},
        headers=auth_headers,
    )
    assert resp.status_code == 201
    assert role_id in resp.json()["roles_failed"]


def test_deprovision(client, auth_headers, db):
    user = _create_test_user(client, auth_headers, "deprovtest")
    role_id = _create_test_role(db)
    group_id = _create_test_group(db)

    client.post(
        "/api/v1/provisioning/provision",
        json={"user_id": user["id"], "role_ids": [role_id], "group_ids": [group_id]},
        headers=auth_headers,
    )

    resp = client.post(
        "/api/v1/provisioning/deprovision",
        json={
            "user_id": user["id"],
            "role_ids": [role_id],
            "group_ids": [group_id],
            "reason": "Offboarding",
        },
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert role_id in data["roles_revoked"]
    assert group_id in data["groups_removed"]


def test_deprovision_all(client, auth_headers, db):
    user = _create_test_user(client, auth_headers, "deprovall")
    role_id = _create_test_role(db)
    group_id = _create_test_group(db)

    client.post(
        "/api/v1/provisioning/provision",
        json={"user_id": user["id"], "role_ids": [role_id], "group_ids": [group_id]},
        headers=auth_headers,
    )

    resp = client.delete(
        f"/api/v1/provisioning/deprovision-all/{user['id']}",
        headers=auth_headers,
    )
    assert resp.status_code == 204

    from cloud_ad.models.role import UserRole
    from cloud_ad.models.group import GroupMembership
    assert db.query(UserRole).filter(UserRole.user_id == user["id"]).count() == 0
    assert db.query(GroupMembership).filter(GroupMembership.user_id == user["id"]).count() == 0
