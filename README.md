# Cloud-Based Active Directory

A REST API that demonstrates Cloud IAM, RBAC design, directory services, access provisioning, and identity lifecycle management.

Skills demonstrated: Cloud IAM, RBAC design, directory services, access provisioning, identity lifecycle management, least-privilege access models, secure cloud authentication flows.

---

## Project structure

```
cloud_ad/
  config.py            - settings via pydantic-settings + .env
  database.py          - SQLAlchemy engine, session, and init_db
  models/
    user.py            - User model with status lifecycle
    role.py            - Permission, Role, RolePermission, UserRole
    group.py           - Group, GroupMembership
    audit.py           - AuditLog with full event enum
  schemas/
    auth.py            - login/token/password request+response schemas
    user.py            - user create/update/response schemas
    role.py            - role/permission schemas
    group.py           - group schemas
    provisioning.py    - provision/deprovision request+result schemas
  services/
    auth.py            - password hashing, JWT tokens, authentication
    identity.py        - full user lifecycle (create/update/suspend/activate/deactivate/delete)
    rbac.py            - role and permission management, access checks
    directory.py       - group and membership management
    provisioning.py    - bulk access provisioning and deprovisioning
    audit.py           - audit log writes and queries
  api/
    deps.py            - FastAPI dependencies: current_user, require_admin, require_permission
    routes/
      auth.py          - POST /auth/login, /auth/refresh, GET /auth/me, POST /auth/change-password
      users.py         - CRUD + status lifecycle for /users
      roles.py         - CRUD for /roles, /roles/assign, /roles/revoke
      groups.py        - CRUD + membership for /groups
      provisioning.py  - POST /provisioning/provision, /provisioning/deprovision
      audit.py         - GET /audit
  main.py              - FastAPI app with lifespan and router registration
scripts/
  seed.py              - creates system roles, permissions, groups, and demo users
tests/
  conftest.py          - in-memory SQLite fixtures, test client, admin user/token
  test_auth.py         - login, refresh, change-password, suspended user
  test_identity.py     - full user lifecycle tests
  test_rbac.py         - role creation, assignment, revocation, permission checks
  test_provisioning.py - provision, deprovision, deprovision-all
```

---

## Setup

**Requirements:** Python 3.11+

```bash
python -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt

cp .env.example .env
# Edit .env and set JWT_SECRET_KEY to a strong random string

python -m scripts.seed
uvicorn cloud_ad.main:app --reload
```

API docs available at: `http://localhost:8000/docs`

---

## Quick start

```bash
# Login as admin
curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "alice.admin", "password": "Admin@1234"}' | jq .

# Use the access_token from above
TOKEN="<access_token>"

# Create a user
curl -s -X POST http://localhost:8000/api/v1/users \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"username": "john.doe", "email": "john@example.com", "password": "John@1234", "full_name": "John Doe", "department": "Engineering"}'

# Provision access
curl -s -X POST http://localhost:8000/api/v1/provisioning/provision \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"user_id": 8, "role_ids": [5], "group_ids": [1], "reason": "New hire"}'

# View audit trail
curl -s http://localhost:8000/api/v1/audit \
  -H "Authorization: Bearer $TOKEN" | jq .
```

---

## Authentication

The API uses JWT bearer tokens. Tokens expire after 30 minutes (configurable). A refresh token valid for 7 days is issued at login to obtain new access tokens without re-authenticating.

All endpoints except `/health` require a valid bearer token. Endpoints that modify data additionally require the caller to hold the relevant permission on their assigned roles.

---

## RBAC model

Permissions follow a `resource:action` naming convention (e.g. `users:read`, `roles:write`). Roles are collections of permissions. Users are assigned roles. Role assignments can carry an optional expiry date to enforce time-limited access.

System roles seeded by `scripts/seed.py`:

| Role             | Permissions                                                        |
|------------------|--------------------------------------------------------------------|
| super-admin      | all                                                                |
| iam-engineer     | users r/w, roles r/w, groups r/w, provisioning, audit             |
| hr-manager       | users r/w, groups r/w                                             |
| security-analyst | users r, roles r, groups r, audit r                               |
| employee         | users r, groups r                                                  |

Admins (`is_admin=True`) bypass permission checks entirely.

---

## Identity lifecycle

```
pending -> active -> suspended -> active
                  -> deactivated
```

Deactivated users lose all role and group assignments. Suspended users retain assignments but cannot log in.

---

## Running tests

```bash
pytest -v
```

All tests use an in-memory SQLite database isolated per test function.

---

## Demo credentials

| Username       | Password      | Role             |
|----------------|---------------|------------------|
| alice.admin    | Admin@1234    | super-admin      |
| bob.iam        | BobPass@99    | iam-engineer     |
| carol.hr       | Carol@5678    | hr-manager       |
| dave.analyst   | Dave@3456     | security-analyst |
| eve.dev        | EvePass@77    | employee         |
