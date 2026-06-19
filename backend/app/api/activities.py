from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.activity import ActivityCompletion
from app.services import activity_library as lib
from app.services.activity_library import ActivityTrack
from app.services.audit_service import record as audit_record
from app.services.recommendation_service import recommend_activities

router = APIRouter(prefix="/activities", tags=["activities"])


class CompletionRequest(BaseModel):
    student_id_hashed: str = Field(..., min_length=1, max_length=128)
    started_at: Optional[str] = Field(default=None, description="ISO datetime")
    duration_sec: Optional[int] = Field(default=None, ge=0, le=7200)
    pre_suds: Optional[int] = Field(default=None, ge=0, le=10)
    post_suds: Optional[int] = Field(default=None, ge=0, le=10)
    note: Optional[str] = Field(default=None, max_length=500)


class CompletionOut(BaseModel):
    id: int
    student_id_hashed: str
    activity_code: str
    started_at: str
    completed_at: str
    duration_sec: Optional[int]
    pre_suds: Optional[int]
    post_suds: Optional[int]
    suds_delta: Optional[int]
    note: Optional[str]


@router.get("")
def list_activities(
    track: Optional[ActivityTrack] = Query(default=None),
    tag: Optional[str] = Query(default=None),
) -> List[dict]:
    return [a.to_dict() for a in lib.list_all(track=track, tag=tag)]


@router.get("/{code}")
def get_activity(code: str) -> dict:
    a = lib.get(code)
    if a is None:
        raise HTTPException(status_code=404, detail=f"unknown activity: {code}")
    return a.to_dict()


@router.post("/{code}/complete", response_model=CompletionOut)
def complete_activity(code: str, req: CompletionRequest, db: Session = Depends(get_db)) -> CompletionOut:
    a = lib.get(code)
    if a is None:
        raise HTTPException(status_code=404, detail=f"unknown activity: {code}")

    started_at = None
    if req.started_at:
        try:
            started_at = datetime.fromisoformat(req.started_at)
        except ValueError:
            raise HTTPException(status_code=400, detail="started_at: ISO datetime 필요")
    if started_at is None:
        # duration 기반 추정
        if req.duration_sec is not None:
            started_at = datetime.now(timezone.utc).replace(microsecond=0)
        else:
            started_at = datetime.now(timezone.utc)

    completion = ActivityCompletion(
        student_id_hashed=req.student_id_hashed,
        activity_code=code,
        started_at=started_at,
        duration_sec=req.duration_sec,
        pre_suds=req.pre_suds,
        post_suds=req.post_suds,
        note=req.note,
    )
    db.add(completion)
    db.commit()
    db.refresh(completion)

    suds_delta = None
    if req.pre_suds is not None and req.post_suds is not None:
        suds_delta = req.post_suds - req.pre_suds

    audit_record(
        db,
        event_type="activity_completed",
        actor=f"student:{req.student_id_hashed}",
        subject_ref=f"student:{req.student_id_hashed}",
        payload={
            "activity_code": code,
            "duration_sec": req.duration_sec,
            "pre_suds": req.pre_suds,
            "post_suds": req.post_suds,
            "suds_delta": suds_delta,
        },
    )

    return CompletionOut(
        id=completion.id,
        student_id_hashed=completion.student_id_hashed,
        activity_code=code,
        started_at=completion.started_at.isoformat(),
        completed_at=completion.completed_at.isoformat(),
        duration_sec=completion.duration_sec,
        pre_suds=completion.pre_suds,
        post_suds=completion.post_suds,
        suds_delta=suds_delta,
        note=completion.note,
    )


@router.get("/recommend/{student_id_hashed}")
def recommend(
    student_id_hashed: str,
    top_k: int = Query(default=3, ge=1, le=10),
    db: Session = Depends(get_db),
) -> List[dict]:
    """학생의 최근 체크인 mood 차원에 기반한 활동 추천."""
    recs = recommend_activities(db, student_id_hashed=student_id_hashed, top_k=top_k)
    return [r.to_dict() for r in recs]


@router.get("/student/{student_id_hashed}/completions", response_model=List[CompletionOut])
def list_completions(
    student_id_hashed: str,
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> List[CompletionOut]:
    stmt = (
        select(ActivityCompletion)
        .where(ActivityCompletion.student_id_hashed == student_id_hashed)
        .order_by(ActivityCompletion.completed_at.desc())
        .limit(limit)
    )
    rows = db.execute(stmt).scalars().all()
    out = []
    for c in rows:
        delta = (c.post_suds - c.pre_suds) if (c.pre_suds is not None and c.post_suds is not None) else None
        out.append(CompletionOut(
            id=c.id,
            student_id_hashed=c.student_id_hashed,
            activity_code=c.activity_code,
            started_at=c.started_at.isoformat(),
            completed_at=c.completed_at.isoformat(),
            duration_sec=c.duration_sec,
            pre_suds=c.pre_suds,
            post_suds=c.post_suds,
            suds_delta=delta,
            note=c.note,
        ))
    return out
