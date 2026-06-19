from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import csrf_guard
from app.api.schemas import ConsentGrantRequest, ConsentRecord
from app.db import get_db
from app.models.consent import Consent, ConsentScope, ConsentStatus
from app.services.audit_service import record as audit_record

router = APIRouter(prefix="/consent", tags=["consent"], dependencies=[Depends(csrf_guard)])


def _to_record(c: Consent) -> ConsentRecord:
    return ConsentRecord(
        id=c.id,
        student_id_hashed=c.student_id_hashed,
        scope=c.scope,
        status=c.status,
        granted_by=c.granted_by,
        granted_at=c.granted_at.isoformat() if c.granted_at else None,
        revoked_at=c.revoked_at.isoformat() if c.revoked_at else None,
        expires_at=c.expires_at.isoformat() if c.expires_at else None,
    )


@router.post("/grant", response_model=ConsentRecord)
def grant(req: ConsentGrantRequest, db: Session = Depends(get_db)) -> ConsentRecord:
    # scope 검증
    try:
        ConsentScope(req.scope)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"unknown scope: {req.scope}")

    expires_dt = None
    if req.expires_at:
        try:
            expires_dt = datetime.fromisoformat(req.expires_at)
        except ValueError:
            raise HTTPException(status_code=400, detail="expires_at: ISO datetime 필요")

    consent = Consent(
        student_id_hashed=req.student_id_hashed,
        scope=req.scope,
        status=ConsentStatus.GRANTED.value,
        granted_by=req.granted_by,
        granted_at=datetime.now(timezone.utc),
        expires_at=expires_dt,
        notes=req.notes,
    )
    db.add(consent)
    db.commit()
    db.refresh(consent)

    audit_record(
        db,
        event_type="consent_granted",
        actor=req.granted_by,
        subject_ref=f"student:{req.student_id_hashed}",
        payload={"scope": req.scope, "consent_id": consent.id},
    )
    return _to_record(consent)


@router.post("/{consent_id}/revoke", response_model=ConsentRecord)
def revoke(consent_id: int, revoked_by: str = Query(..., description="who is revoking"), db: Session = Depends(get_db)) -> ConsentRecord:
    consent = db.get(Consent, consent_id)
    if consent is None:
        raise HTTPException(status_code=404, detail="consent not found")
    consent.status = ConsentStatus.REVOKED.value
    consent.revoked_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(consent)
    audit_record(
        db,
        event_type="consent_revoked",
        actor=revoked_by,
        subject_ref=f"student:{consent.student_id_hashed}",
        payload={"scope": consent.scope, "consent_id": consent.id},
    )
    return _to_record(consent)


@router.get("/student/{student_id_hashed}", response_model=List[ConsentRecord])
def list_for_student(student_id_hashed: str, db: Session = Depends(get_db)) -> List[ConsentRecord]:
    stmt = select(Consent).where(Consent.student_id_hashed == student_id_hashed)
    rows = db.execute(stmt).scalars().all()
    return [_to_record(c) for c in rows]
