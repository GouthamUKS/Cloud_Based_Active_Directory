from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from cloud_ad.api.deps import require_admin, require_permission
from cloud_ad.database import get_db
from cloud_ad.models.role import Permission, Role, UserRole
from cloud_ad.models.user import User
from cloud_ad.schemas.role import (
    PermissionCreate,
    PermissionResponse,
    RoleAssignRequest,
    RoleCreate,
    RoleResponse,
    RoleRevokeRequest,
    RoleSummary,
    RoleUpdate,
)
from cloud_ad.services.rbac import RBACService

router = APIRouter(prefix="/roles", tags=["roles"])


@router.get("/permissions", response_model=list[PermissionResponse])
def list_permissions(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("roles:read")),
) -> list[Permission]:
    return RBACService(db).list_permissions()


@router.post("/permissions", response_model=PermissionResponse, status_code=status.HTTP_201_CREATED)
def create_permission(
    payload: PermissionCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> Permission:
    try:
        return RBACService(db).create_permission(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get("", response_model=list[RoleSummary])
def list_roles(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("roles:read")),
) -> list[Role]:
    return RBACService(db).list_roles()


@router.post("", response_model=RoleResponse, status_code=status.HTTP_201_CREATED)
def create_role(
    payload: RoleCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> Role:
    try:
        return RBACService(db).create_role(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get("/{role_id}", response_model=RoleResponse)
def get_role(
    role_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("roles:read")),
) -> Role:
    try:
        return RBACService(db).get_role(role_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.patch("/{role_id}", response_model=RoleResponse)
def update_role(
    role_id: int,
    payload: RoleUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> Role:
    try:
        return RBACService(db).update_role(role_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/assign", status_code=status.HTTP_201_CREATED)
def assign_role(
    payload: RoleAssignRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permission("roles:write")),
) -> dict:
    try:
        assignment = RBACService(db).assign_role(payload, actor_id=actor.id)
        return {"message": "Role assigned", "assignment_id": assignment.id}
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/revoke", status_code=status.HTTP_200_OK)
def revoke_role(
    payload: RoleRevokeRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permission("roles:write")),
) -> dict:
    try:
        RBACService(db).revoke_role(payload, actor_id=actor.id)
        return {"message": "Role revoked"}
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/user/{user_id}/permissions", response_model=list[str])
def get_user_permissions(
    user_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("roles:read")),
) -> list[str]:
    return sorted(RBACService(db).get_user_permissions(user_id))
