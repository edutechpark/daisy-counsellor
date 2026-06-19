import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.schemas import RiskScanRequest, RiskScanResponse
from app.db import get_db
from app.models.risk import RiskEvent
from app.safety.cascade import assess, assess_conversation
from app.services.audit_service import record as audit_record

router = APIRouter(prefix="/risk", tags=["risk"])


@router.post("/scan", response_model=RiskScanResponse)
def scan_text(req: RiskScanRequest, db: Session = Depends(get_db)) -> RiskScanResponse:
    if not req.text and not req.messages:
        raise HTTPException(status_code=400, detail="text 또는 messages 중 하나는 필수")

    if req.messages:
        assessment = assess_conversation(req.messages)
    else:
        assessment = assess(req.text or "")

    # 영속화 (위험 이상만)
    if assessment.level.value != "none" and req.student_id:
        db.add(
            RiskEvent(
                student_id_hashed=req.student_id,
                session_id=req.session_id,
                level=assessment.level.value,
                score=assessment.score,
                layer=assessment.layer,
                redacted_text=None,  # Phase 1: 가명화 처리 후 저장
                categories_json=json.dumps(
                    {c.value: round(s, 3) for c, s in assessment.categories.items()},
                    ensure_ascii=False,
                ),
                explanations_json=json.dumps(assessment.explanations, ensure_ascii=False),
            )
        )
        db.commit()

        audit_record(
            db,
            event_type="risk_assessed",
            actor="system:risk_engine_l1",
            subject_ref=f"student:{req.student_id}",
            payload=assessment.to_dict(),
        )

    return RiskScanResponse(**assessment.to_dict())
