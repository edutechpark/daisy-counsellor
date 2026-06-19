"""Audit service — 모든 안전 critical 액션을 audit_events에 기록."""

import json
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.models.audit import AuditEvent


def record(
    db: Session,
    *,
    event_type: str,
    actor: str = "system",
    subject_ref: Optional[str] = None,
    payload: Optional[Dict[str, Any]] = None,
) -> AuditEvent:
    event = AuditEvent(
        event_type=event_type,
        actor=actor,
        subject_ref=subject_ref,
        payload_json=json.dumps(payload or {}, ensure_ascii=False, default=str),
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event
