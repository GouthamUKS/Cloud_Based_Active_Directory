from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from cloud_ad.api.deps import require_permission
from cloud_ad.database import get_db
from cloud_ad.models.group import Group
from cloud_ad.models.user import User
from cloud_ad.schemas.group import GroupCreate, GroupMemberAdd, GroupResponse, GroupSummary, GroupUpdate
from cloud_ad.schemas.user import UserSummary
from cloud_ad.services.directory import DirectoryService

router = APIRouter(prefix="/groups", tags=["groups"])


@router.get("", response_model=list[GroupSummary])
def list_groups(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("groups:read")),
) -> list[Group]:
    return DirectoryService(db).list_groups()


@router.post("", response_model=GroupResponse, status_code=status.HTTP_201_CREATED)
def create_group(
    payload: GroupCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permission("groups:write")),
) -> Group:
    try:
        return DirectoryService(db).create_group(payload, actor_id=actor.id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get("/{group_id}", response_model=GroupResponse)
def get_group(
    group_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("groups:read")),
) -> Group:
    try:
        return DirectoryService(db).get_group(group_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.patch("/{group_id}", response_model=GroupResponse)
def update_group(
    group_id: int,
    payload: GroupUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("groups:write")),
) -> Group:
    try:
        return DirectoryService(db).update_group(group_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/{group_id}/members", status_code=status.HTTP_201_CREATED)
def add_member(
    group_id: int,
    payload: GroupMemberAdd,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permission("groups:write")),
) -> dict:
    try:
        DirectoryService(db).add_member(group_id, payload, actor_id=actor.id)
        return {"message": "Member added"}
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.delete("/{group_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(
    group_id: int,
    user_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permission("groups:write")),
) -> None:
    try:
        DirectoryService(db).remove_member(group_id, user_id, actor_id=actor.id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/{group_id}/members", response_model=list[UserSummary])
def list_members(
    group_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("groups:read")),
) -> list[User]:
    memberships = DirectoryService(db).list_members(group_id)
    return [m.user for m in memberships]
