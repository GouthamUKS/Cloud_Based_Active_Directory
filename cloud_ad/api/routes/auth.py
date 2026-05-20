from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from cloud_ad.api.deps import get_current_user
from cloud_ad.database import get_db
from cloud_ad.models.user import User
from cloud_ad.schemas.auth import LoginRequest, PasswordChangeRequest, RefreshRequest, TokenResponse
from cloud_ad.schemas.user import UserResponse
from cloud_ad.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    ip = request.client.host if request.client else None
    try:
        svc = AuthService(db)
        user = svc.authenticate(payload.username, payload.password, ip_address=ip)
        tokens = svc.issue_tokens(user)
        return TokenResponse(**tokens)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc


@router.post("/refresh", response_model=TokenResponse)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)) -> TokenResponse:
    try:
        tokens = AuthService(db).refresh_access_token(payload.refresh_token)
        return TokenResponse(**tokens)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)) -> User:
    return current_user


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    payload: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    try:
        AuthService(db).change_password(
            user=current_user,
            current_password=payload.current_password,
            new_password=payload.new_password,
            actor_id=current_user.id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
