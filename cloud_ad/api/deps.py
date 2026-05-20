from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from cloud_ad.database import get_db
from cloud_ad.models.audit import AuditEventType
from cloud_ad.models.user import User
from cloud_ad.services.audit import AuditService
from cloud_ad.services.auth import AuthService

bearer_scheme = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    try:
        return AuthService(db).get_user_from_token(credentials.credentials)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if not current_user.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return current_user


def require_permission(permission_name: str):
    def checker(
        request: Request,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        from cloud_ad.services.rbac import RBACService

        if current_user.is_admin:
            return current_user

        rbac = RBACService(db)
        if not rbac.has_permission(current_user.id, permission_name):
            AuditService(db).log(
                event_type=AuditEventType.permission_denied,
                actor_id=current_user.id,
                details=f"Denied '{permission_name}' on {request.url.path}",
                ip_address=request.client.host if request.client else None,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission '{permission_name}' required",
            )
        return current_user

    return checker
