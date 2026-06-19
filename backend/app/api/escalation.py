from dataclasses import asdict
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.schemas import EscalationHandleRequest, EscalationHandleResponse, RiskScanResponse
from app.db import get_db
from app.models.escalation import CaseStatus, EscalationCase
from app.safety.escalation import (
    EscalationTier,
    InMemoryRouter,
    handle,
)
from app.safety.risk_engine import assess, assess_conversation
from app.services.audit_service import record as audit_record

router = APIRouter(prefix="/escalation", tags=["escalation"])


# 경증 자가관리(T0/T1) 외에는 case 생성
_HUMAN_REVIEW_TIERS = {
    EscalationTier.T2_ASYNC_TEACHER,
    EscalationTier.T3_LIVE_TEACHER,
    EscalationTier.T4_EXTERNAL,
}


@router.post("/handle", response_model=EscalationHandleResponse)
def handle_event(req: EscalationHandleRequest, db: Session = Depends(get_db)) -> EscalationHandleResponse:
    if not req.text and not req.messages:
        raise HTTPException(status_code=400, detail="text 또는 messages 중 하나는 필수")

    if req.messages:
        assessment = assess_conversation(req.messages)
    else:
        assessment = assess(req.text or "")

    router_inmem = InMemoryRouter()
    decision = handle(assessment, student_id=req.student_id, router=router_inmem)

    # 인간 검토가 필요한 단계면 EscalationCase 생성
    if EscalationTier(decision.tier.value) in _HUMAN_REVIEW_TIERS:
        case = EscalationCase(
            student_id_hashed=req.student_id,
            tier=decision.tier.value,
            status=CaseStatus.OPEN.value,
        )
        db.add(case)
        db.commit()
        db.refresh(case)
        audit_record(
            db,
            event_type="escalation_case_opened",
            actor="system:escalation_orchestrator",
            subject_ref=f"student:{req.student_id}",
            payload={"case_id": case.id, "tier": case.tier, "level": assessment.level.value},
        )

    # 알림 발송 audit
    for nt in router_inmem.sent:
        audit_record(
            db,
            event_type="notification_routed",
            actor="system:escalation_orchestrator",
            subject_ref=f"student:{req.student_id}",
            payload={
                "audience": nt.audience,
                "channel": nt.channel,
                "urgency": nt.urgency,
                "payload": nt.payload,
            },
        )

    return EscalationHandleResponse(
        risk=RiskScanResponse(**assessment.to_dict()),
        decision=decision.to_dict(),
        notifications=[
            {
                "audience": nt.audience,
                "channel": nt.channel,
                "urgency": nt.urgency,
                "payload": nt.payload,
            }
            for nt in router_inmem.sent
        ],
    )
