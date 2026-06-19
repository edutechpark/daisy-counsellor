"""Session Summary API — 교사 검토 워크플로우."""

import json
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import csrf_guard, require_teacher_or_admin
from app.db import get_db
from app.models.session_summary import SessionSummary
from app.models.user import User
from app.services.llm.base import LLMProvider
from app.services.llm.factory import get_provider
from app.services.summary_service import (
    SummaryAspects,
    edit_summary,
    get_summary,
    get_summary_for_conversation,
    summarize_conversation,
)

router = APIRouter(prefix="/summary", tags=["summary"], dependencies=[Depends(csrf_guard)])


def get_summary_llm() -> LLMProvider:
    return get_provider()


class RiskFactorOut(BaseModel):
    category: Optional[str] = None
    quote: Optional[str] = None
    severity: Optional[str] = None


class AspectsBody(BaseModel):
    emotional_state: Optional[str] = None
    presenting_issue: Optional[str] = None
    risk_factors: List[Dict[str, Any]] = Field(default_factory=list)
    interventions_used: Optional[str] = None
    self_assessment: Optional[str] = None
    next_recommendation: Optional[str] = None


class SummaryOut(BaseModel):
    id: int
    conversation_id: int
    student_id_hashed: str
    aspects: Dict[str, Any]
    llm_provider: Optional[str]
    llm_model: Optional[str]
    reviewed_by: Optional[str]
    reviewed_at: Optional[str]
    edited: bool
    hallucination_flag: bool
    created_at: str
    updated_at: str


def _to_out(s: SessionSummary) -> SummaryOut:
    try:
        aspects = json.loads(s.aspects_json or "{}")
    except json.JSONDecodeError:
        aspects = {}
    return SummaryOut(
        id=s.id,
        conversation_id=s.conversation_id,
        student_id_hashed=s.student_id_hashed,
        aspects=aspects,
        llm_provider=s.llm_provider,
        llm_model=s.llm_model,
        reviewed_by=s.reviewed_by,
        reviewed_at=s.reviewed_at.isoformat() if s.reviewed_at else None,
        edited=s.edited,
        hallucination_flag=s.hallucination_flag,
        created_at=s.created_at.isoformat(),
        updated_at=s.updated_at.isoformat(),
    )


@router.post("/conversation/{conversation_id}", response_model=SummaryOut)
def generate(
    conversation_id: int,
    force: bool = False,
    actor: User = Depends(require_teacher_or_admin),
    llm: LLMProvider = Depends(get_summary_llm),
    db: Session = Depends(get_db),
) -> SummaryOut:
    try:
        result = summarize_conversation(
            db,
            conversation_id=conversation_id,
            actor=f"teacher:{actor.id}",
            llm=llm,
            force=force,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    summary = db.get(SessionSummary, result.summary_id)
    return _to_out(summary)  # type: ignore[arg-type]


@router.get("/conversation/{conversation_id}", response_model=SummaryOut)
def fetch(
    conversation_id: int,
    actor: User = Depends(require_teacher_or_admin),
    db: Session = Depends(get_db),
) -> SummaryOut:
    s = get_summary_for_conversation(db, conversation_id)
    if s is None:
        raise HTTPException(status_code=404, detail="summary not found")
    return _to_out(s)


@router.put("/{summary_id}", response_model=SummaryOut)
def edit(
    summary_id: int,
    body: AspectsBody,
    actor: User = Depends(require_teacher_or_admin),
    db: Session = Depends(get_db),
) -> SummaryOut:
    try:
        s = edit_summary(
            db,
            summary_id=summary_id,
            actor=f"teacher:{actor.id}",
            aspects=SummaryAspects(
                emotional_state=body.emotional_state,
                presenting_issue=body.presenting_issue,
                risk_factors=body.risk_factors,
                interventions_used=body.interventions_used,
                self_assessment=body.self_assessment,
                next_recommendation=body.next_recommendation,
            ),
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return _to_out(s)
