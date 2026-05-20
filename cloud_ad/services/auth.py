from datetime import UTC, datetime, timedelta

import bcrypt
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from cloud_ad.config import get_settings
from cloud_ad.models.audit import AuditEventType
from cloud_ad.models.user import User, UserStatus

settings = get_settings()


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=settings.bcrypt_rounds)).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


def create_access_token(user_id: int, extra_claims: dict | None = None) -> str:
    now = datetime.now(UTC)
    expire = now + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": expire,
        "type": "access",
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(user_id: int) -> str:
    now = datetime.now(UTC)
    expire = now + timedelta(days=settings.refresh_token_expire_days)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": expire,
        "type": "refresh",
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except JWTError as exc:
        raise ValueError("Invalid or expired token") from exc


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def authenticate(self, username: str, password: str, ip_address: str | None = None) -> User:
        from cloud_ad.services.audit import AuditService

        audit = AuditService(self.db)
        user = self.db.query(User).filter(User.username == username.lower()).first()

        if not user or not verify_password(password, user.hashed_password):
            if user:
                audit.log(
                    event_type=AuditEventType.login_failed,
                    actor_id=user.id,
                    details=f"Failed login attempt for '{username}'",
                    ip_address=ip_address,
                )
            raise ValueError("Invalid username or password")

        if user.status != UserStatus.active:
            raise ValueError(f"Account is {user.status.value}")

        user.last_login = datetime.now(UTC)
        self.db.commit()

        audit.log(
            event_type=AuditEventType.login_success,
            actor_id=user.id,
            details="Successful login",
            ip_address=ip_address,
        )
        return user

    def issue_tokens(self, user: User) -> dict:
        access_token = create_access_token(user.id)
        refresh_token = create_refresh_token(user.id)
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": settings.access_token_expire_minutes * 60,
        }

    def refresh_access_token(self, refresh_token: str) -> dict:
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh":
            raise ValueError("Token is not a refresh token")
        user_id = int(payload["sub"])
        user = self.db.get(User, user_id)
        if not user or user.status != UserStatus.active:
            raise ValueError("User not found or inactive")
        return self.issue_tokens(user)

    def get_user_from_token(self, token: str) -> User:
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise ValueError("Token is not an access token")
        user_id = int(payload["sub"])
        user = self.db.get(User, user_id)
        if not user:
            raise ValueError("User not found")
        if user.status != UserStatus.active:
            raise ValueError(f"Account is {user.status.value}")
        return user

    def change_password(
        self, user: User, current_password: str, new_password: str, actor_id: int | None = None
    ) -> None:
        from cloud_ad.services.audit import AuditService

        if not verify_password(current_password, user.hashed_password):
            raise ValueError("Current password is incorrect")
        if len(new_password) < 8:
            raise ValueError("New password must be at least 8 characters")

        user.hashed_password = hash_password(new_password)
        self.db.commit()

        AuditService(self.db).log(
            event_type=AuditEventType.password_changed,
            actor_id=actor_id or user.id,
            target_type="user",
            target_id=user.id,
            details="Password changed",
        )
