import pytest


def test_create_user(client, auth_headers):
    resp = client.post(
        "/api/v1/users",
        json={
            "username": "newuser",
            "email": "newuser@test.com",
            "password": "Pass@1234",
            "full_name": "New User",
            "department": "Engineering",
        },
        headers=auth_headers,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["username"] == "newuser"
    assert data["status"] == "active"


def test_create_user_duplicate_username(client, auth_headers):
    payload = {
        "username": "dupuser",
        "email": "dup1@test.com",
        "password": "Pass@1234",
        "full_name": "Dup User",
    }
    client.post("/api/v1/users", json=payload, headers=auth_headers)
    payload["email"] = "dup2@test.com"
    resp = client.post("/api/v1/users", json=payload, headers=auth_headers)
    assert resp.status_code == 409


def test_create_user_duplicate_email(client, auth_headers):
    payload = {
        "username": "user1",
        "email": "shared@test.com",
        "password": "Pass@1234",
        "full_name": "User One",
    }
    client.post("/api/v1/users", json=payload, headers=auth_headers)
    payload["username"] = "user2"
    resp = client.post("/api/v1/users", json=payload, headers=auth_headers)
    assert resp.status_code == 409


def test_get_user(client, auth_headers):
    create = client.post(
        "/api/v1/users",
        json={"username": "getme", "email": "getme@test.com", "password": "Pass@1234", "full_name": "Get Me"},
        headers=auth_headers,
    )
    user_id = create.json()["id"]
    resp = client.get(f"/api/v1/users/{user_id}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["id"] == user_id


def test_get_user_not_found(client, auth_headers):
    resp = client.get("/api/v1/users/99999", headers=auth_headers)
    assert resp.status_code == 404


def test_list_users(client, auth_headers):
    resp = client.get("/api/v1/users", headers=auth_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_update_user(client, auth_headers):
    create = client.post(
        "/api/v1/users",
        json={"username": "updateme", "email": "updateme@test.com", "password": "Pass@1234", "full_name": "Old Name"},
        headers=auth_headers,
    )
    user_id = create.json()["id"]
    resp = client.patch(
        f"/api/v1/users/{user_id}",
        json={"full_name": "New Name", "department": "Finance"},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["full_name"] == "New Name"
    assert resp.json()["department"] == "Finance"


def test_suspend_user(client, auth_headers):
    create = client.post(
        "/api/v1/users",
        json={"username": "suspendme", "email": "suspendme@test.com", "password": "Pass@1234", "full_name": "Suspend"},
        headers=auth_headers,
    )
    user_id = create.json()["id"]
    resp = client.patch(
        f"/api/v1/users/{user_id}/status",
        json={"status": "suspended", "reason": "Policy violation"},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "suspended"


def test_activate_user(client, auth_headers):
    create = client.post(
        "/api/v1/users",
        json={"username": "activate", "email": "activate@test.com", "password": "Pass@1234", "full_name": "Activate"},
        headers=auth_headers,
    )
    user_id = create.json()["id"]
    client.patch(f"/api/v1/users/{user_id}/status", json={"status": "suspended"}, headers=auth_headers)
    resp = client.patch(f"/api/v1/users/{user_id}/status", json={"status": "active"}, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "active"


def test_delete_user(client, auth_headers):
    create = client.post(
        "/api/v1/users",
        json={"username": "deleteme", "email": "deleteme@test.com", "password": "Pass@1234", "full_name": "Delete"},
        headers=auth_headers,
    )
    user_id = create.json()["id"]
    resp = client.delete(f"/api/v1/users/{user_id}", headers=auth_headers)
    assert resp.status_code == 204
    assert client.get(f"/api/v1/users/{user_id}", headers=auth_headers).status_code == 404
