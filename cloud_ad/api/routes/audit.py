from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from cloud_ad.api.deps import require_permission
from cloud_ad.database import get_db
from cloud_ad.models.audit import AuditEventType, AuditLog
from cloud_ad.models.user import User
from cloud_ad.services.audit import AuditService
from pydantic import BaseModel


class AuditLogResponse(BaseModel):
    id: int
    event_type: AuditEventType
    actor_id: int | None
    target_type: str | None
    target_id: int | None
    details: str | None
    ip_address: str | None
    timestamp: datetime

    model_config = {"from_attributes": True}


router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("", response_model=list[AuditLogResponse])
def get_audit_logs(
    actor_id: int | None = Query(None),
    target_type: str | None = Query(None),
    target_id: int | None = Query(None),
    event_type: AuditEventType | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("audit:read")),
) -> list[AuditLog]:
    return AuditService(db).get_logs(
        actor_id=actor_id,
        target_type=target_type,
        target_id=target_id,
        event_type=event_type,
        skip=skip,
        limit=limit,
    )
