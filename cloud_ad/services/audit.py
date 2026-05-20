from sqlalchemy.orm import Session

from cloud_ad.models.audit import AuditEventType, AuditLog


class AuditService:
    """Writes and reads the immutable audit trail for all identity and access events."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def log(
        self,
        event_type: AuditEventType,
        actor_id: int | None = None,
        target_type: str | None = None,
        target_id: int | None = None,
        details: str | None = None,
        ip_address: str | None = None,
    ) -> AuditLog:
        entry = AuditLog(
            event_type=event_type,
            actor_id=actor_id,
            target_type=target_type,
            target_id=target_id,
            details=details,
            ip_address=ip_address,
        )
        self.db.add(entry)
        self.db.commit()
        self.db.refresh(entry)
        return entry

    def get_logs(
        self,
        actor_id: int | None = None,
        target_type: str | None = None,
        target_id: int | None = None,
        event_type: AuditEventType | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[AuditLog]:
        query = self.db.query(AuditLog)
        if actor_id is not None:
            query = query.filter(AuditLog.actor_id == actor_id)
        if target_type:
            query = query.filter(AuditLog.target_type == target_type)
        if target_id is not None:
            query = query.filter(AuditLog.target_id == target_id)
        if event_type:
            query = query.filter(AuditLog.event_type == event_type)
        return query.order_by(AuditLog.timestamp.desc()).offset(skip).limit(limit).all()
