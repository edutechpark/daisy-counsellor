"""Metrics API — admin/teacher 전용 운영 대시보드.

근거: ref/09_clinical_advisory_runbook.md §9.4
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_teacher_or_admin
from app.db import get_db
from app.models.user import User
from app.services import metrics_service

router = APIRouter(prefix="/metrics", tags=["metrics"])


@router.get("/escalation_latency")
def escalation_latency(
    days: int = Query(default=7, ge=1, le=90),
    _: User = Depends(require_teacher_or_admin),
    db: Session = Depends(get_db),
) -> dict:
    return metrics_service.escalation_latency(db, days=days)


@router.get("/risk_distribution")
def risk_distribution(
    days: int = Query(default=7, ge=1, le=90),
    _: User = Depends(require_teacher_or_admin),
    db: Session = Depends(get_db),
) -> dict:
    return metrics_service.risk_distribution(db, days=days)


@router.get("/safety_incidents")
def safety_incidents(
    days: int = Query(default=7, ge=1, le=90),
    _: User = Depends(require_teacher_or_admin),
    db: Session = Depends(get_db),
) -> dict:
    return metrics_service.safety_incidents(db, days=days)


@router.get("/summary_quality")
def summary_quality(
    days: int = Query(default=30, ge=1, le=180),
    _: User = Depends(require_teacher_or_admin),
    db: Session = Depends(get_db),
) -> dict:
    return metrics_service.summary_quality(db, days=days)


@router.get("/checkin_engagement")
def checkin_engagement(
    days: int = Query(default=30, ge=1, le=180),
    _: User = Depends(require_teacher_or_admin),
    db: Session = Depends(get_db),
) -> dict:
    return metrics_service.checkin_engagement(db, days=days)


@router.get("/system_health")
def system_health(
    _: User = Depends(require_teacher_or_admin),
    db: Session = Depends(get_db),
) -> dict:
    return metrics_service.system_health(db)
