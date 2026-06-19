import json
from typing import List, Optional

from fastapi import APIRouter, Cookie, Depends, Header, Query
from sqlalchemy.orm import Session

from app.api.deps import ACCESS_TOKEN_COOKIE, csrf_guard
from app.api.schemas import (
    CheckInOut,
    CheckInSubmitRequest,
    CheckInSubmitResponse,
    CheckInSummaryResponse,
    RiskScanResponse,
)
from app.api.scope import resolve_student_id
from app.db import get_db
from app.services.checkin_service import list_recent_checkins, submit_checkin, summarize

router = APIRouter(prefix="/checkin", tags=["checkin"], dependencies=[Depends(csrf_guard)])


def _to_out(ci) -> CheckInOut:
    try:
        tags = json.loads(ci.derived_tags_json) if ci.derived_tags_json else []
    except json.JSONDecodeError:
        tags = []
    return CheckInOut(
        id=ci.id,
        student_id_hashed=ci.student_id_hashed,
        timestamp=ci.timestamp.isoformat(),
        happiness=ci.happiness,
        sadness=ci.sadness,
        anger=ci.anger,
        stress=ci.stress,
        worry=ci.worry,
        academic_anxiety=ci.academic_anxiety,
        free_text=ci.free_text,
        derived_tags=tags,
        risk_event_id=ci.risk_event_id,
    )


@router.post("/submit", response_model=CheckInSubmitResponse)
def submit(
    req: CheckInSubmitRequest,
    authorization: Optional[str] = Header(default=None),
    cookie_token: Optional[str] = Cookie(default=None, alias=ACCESS_TOKEN_COOKIE),
    db: Session = Depends(get_db),
) -> CheckInSubmitResponse:
    sid = resolve_student_id(
        body_student_id=req.student_id_hashed,
        authorization=authorization,
        cookie_token=cookie_token,
        db=db,
    )
    ci, assessment, decision, notifications = submit_checkin(
        db,
        student_id_hashed=sid,
        happiness=req.happiness,
        sadness=req.sadness,
        anger=req.anger,
        stress=req.stress,
        worry=req.worry,
        academic_anxiety=req.academic_anxiety,
        free_text=req.free_text,
    )
    return CheckInSubmitResponse(
        checkin=_to_out(ci),
        risk=RiskScanResponse(**assessment.to_dict()) if assessment is not None else None,
        decision=decision.to_dict() if decision is not None else None,
        notifications=notifications,
    )


@router.get("/student/{student_id_hashed}", response_model=List[CheckInOut])
def history(
    student_id_hashed: str,
    days: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db),
) -> List[CheckInOut]:
    rows = list_recent_checkins(db, student_id_hashed=student_id_hashed, days=days)
    return [_to_out(r) for r in rows]


@router.get("/student/{student_id_hashed}/summary", response_model=CheckInSummaryResponse)
def get_summary(
    student_id_hashed: str,
    days: int = Query(default=7, ge=1, le=90),
    db: Session = Depends(get_db),
) -> CheckInSummaryResponse:
    s = summarize(db, student_id_hashed=student_id_hashed, days=days)
    return CheckInSummaryResponse(**s)
