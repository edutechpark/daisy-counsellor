from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas import AuditEventOut
from app.db import get_db
from app.models.audit import AuditEvent

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("/events", response_model=List[AuditEventOut])
def list_events(
    event_type: Optional[str] = Query(default=None),
    subject_ref: Optional[str] = Query(default=None),
    limit: int = Query(default=100, le=500),
    db: Session = Depends(get_db),
) -> List[AuditEventOut]:
    stmt = select(AuditEvent).order_by(AuditEvent.id.desc()).limit(limit)
    if event_type:
        stmt = select(AuditEvent).where(AuditEvent.event_type == event_type).order_by(AuditEvent.id.desc()).limit(limit)
    if subject_ref:
        stmt = stmt.where(AuditEvent.subject_ref == subject_ref)
    rows = db.execute(stmt).scalars().all()
    return [
        AuditEventOut(
            id=r.id,
            timestamp=r.timestamp.isoformat(),
            event_type=r.event_type,
            actor=r.actor,
            subject_ref=r.subject_ref,
            payload_json=r.payload_json,
        )
        for r in rows
    ]
