import pytest


def test_login_success(client, admin_user):
    resp = client.post("/api/v1/auth/login", json={"username": "admin", "password": "Admin@1234"})
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_password(client, admin_user):
    resp = client.post("/api/v1/auth/login", json={"username": "admin", "password": "wrong"})
    assert resp.status_code == 401


def test_login_unknown_user(client):
    resp = client.post("/api/v1/auth/login", json={"username": "nobody", "password": "pass"})
    assert resp.status_code == 401


def test_me_authenticated(client, auth_headers):
    resp = client.get("/api/v1/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["username"] == "admin"


def test_me_unauthenticated(client):
    resp = client.get("/api/v1/auth/me")
    assert resp.status_code == 403


def test_token_refresh(client, admin_user):
    login = client.post("/api/v1/auth/login", json={"username": "admin", "password": "Admin@1234"})
    refresh_token = login.json()["refresh_token"]
    resp = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert resp.status_code == 200
    assert "access_token" in resp.json()


def test_change_password(client, auth_headers):
    resp = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "Admin@1234", "new_password": "NewAdmin@5678"},
        headers=auth_headers,
    )
    assert resp.status_code == 204

    login = client.post("/api/v1/auth/login", json={"username": "admin", "password": "NewAdmin@5678"})
    assert login.status_code == 200


def test_change_password_wrong_current(client, auth_headers):
    resp = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "wrong", "new_password": "NewAdmin@5678"},
        headers=auth_headers,
    )
    assert resp.status_code == 400


def test_suspended_user_cannot_login(client, db):
    from cloud_ad.models.user import User, UserStatus
    from cloud_ad.services.auth import hash_password

    user = User(
        username="suspended",
        email="suspended@test.com",
        hashed_password=hash_password("Pass@1234"),
        full_name="Suspended",
        status=UserStatus.suspended,
        is_admin=False,
    )
    db.add(user)
    db.commit()

    resp = client.post("/api/v1/auth/login", json={"username": "suspended", "password": "Pass@1234"})
    assert resp.status_code == 401
