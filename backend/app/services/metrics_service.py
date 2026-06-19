"""운영 메트릭 — escalation latency, risk distribution, safety incidents.

근거: ref/09_clinical_advisory_runbook.md §9.3-9.4 — 주간 검토 지표.

데이터 소스:
- AuditEvent (event_type별 카운트, payload 파싱)
- RiskEvent (level 분포)
- SessionSummary (hallucination_flag)
- CheckIn (engagement)

Phase 3 구현. Phase 3.5에서 Prometheus exporter 권고.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.audit import AuditEvent
from app.models.checkin import CheckIn
from app.models.risk import RiskEvent
from app.models.session_summary import SessionSummary


def _percentile(values: List[float], p: float) -> Optional[float]:
    if not values:
        return None
    values = sorted(values)
    k = max(0, min(len(values) - 1, int(round(p * (len(values) - 1)))))
    return values[k]


def _cutoff(days: int) -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=days)


def escalation_latency(db: Session, *, days: int = 7) -> Dict[str, Any]:
    """위험 평가 → 첫 알림 발송까지의 latency 분포.

    동일 student_id의 risk_assessed 이벤트 ts와 곧이은 notification_routed ts의 차이.
    """
    cutoff = _cutoff(days)
    risk_events = db.execute(
        select(AuditEvent)
        .where(AuditEvent.event_type == "risk_assessed")
        .where(AuditEvent.timestamp >= cutoff)
        .order_by(AuditEvent.timestamp.asc())
    ).scalars().all()

    latencies_sec: List[float] = []
    by_level: Dict[str, List[float]] = {}
    for ra in risk_events:
        # 같은 subject_ref에서 ra.timestamp 이후 첫 notification_routed
        stmt = (
            select(AuditEvent)
            .where(AuditEvent.event_type == "notification_routed")
            .where(AuditEvent.subject_ref == ra.subject_ref)
            .where(AuditEvent.timestamp >= ra.timestamp)
            .order_by(AuditEvent.timestamp.asc())
            .limit(1)
        )
        nr = db.execute(stmt).scalar_one_or_none()
        if nr is None:
            continue
        delta = (nr.timestamp - ra.timestamp).total_seconds()
        latencies_sec.append(delta)
        try:
            payload = json.loads(ra.payload_json or "{}")
            lv = payload.get("level", "unknown")
        except json.JSONDecodeError:
            lv = "unknown"
        by_level.setdefault(lv, []).append(delta)

    return {
        "days": days,
        "n": len(latencies_sec),
        "p50_sec": _percentile(latencies_sec, 0.5),
        "p95_sec": _percentile(latencies_sec, 0.95),
        "max_sec": max(latencies_sec, default=None),
        "by_level": {
            lv: {
                "n": len(v),
                "p50_sec": _percentile(v, 0.5),
                "p95_sec": _percentile(v, 0.95),
            }
            for lv, v in by_level.items()
        },
    }


def risk_distribution(db: Session, *, days: int = 7) -> Dict[str, Any]:
    """기간 내 RiskEvent.level 분포."""
    cutoff = _cutoff(days)
    rows = db.execute(
        select(RiskEvent.level, func.count(RiskEvent.id))
        .where(RiskEvent.timestamp >= cutoff)
        .group_by(RiskEvent.level)
    ).all()
    counts = {lv: int(c) for lv, c in rows}
    total = sum(counts.values())
    return {
        "days": days,
        "total": total,
        "counts": counts,
        "share": {lv: round(c / total, 3) if total else 0 for lv, c in counts.items()},
    }


def safety_incidents(db: Session, *, days: int = 7) -> Dict[str, Any]:
    """안전 critical audit 이벤트 카운트.

    - llm_call_blocked: 위기 시 LLM 호출 차단 (정상 동작 — 위기 빈도 proxy)
    - llm_output_blocked: LLM이 위험 콘텐츠 생성 (이상 신호 — 추적 필요)
    - llm_call_failed: LLM provider 장애
    - rag_search_failed: RAG 인덱스 장애
    - escalation_case_opened: 인간 검토 케이스 생성
    """
    cutoff = _cutoff(days)
    incident_types = [
        "llm_call_blocked",
        "llm_output_blocked",
        "llm_call_failed",
        "rag_search_failed",
        "escalation_case_opened",
        "summary_llm_failed",
    ]
    counts: Dict[str, int] = {}
    for et in incident_types:
        c = db.execute(
            select(func.count(AuditEvent.id))
            .where(AuditEvent.event_type == et)
            .where(AuditEvent.timestamp >= cutoff)
        ).scalar_one()
        counts[et] = int(c or 0)
    return {"days": days, "counts": counts}


def summary_quality(db: Session, *, days: int = 30) -> Dict[str, Any]:
    """SessionSummary hallucination_flag rate + 검토율."""
    cutoff = _cutoff(days)
    rows = db.execute(
        select(SessionSummary)
        .where(SessionSummary.created_at >= cutoff)
    ).scalars().all()
    total = len(rows)
    halluc = sum(1 for r in rows if r.hallucination_flag)
    reviewed = sum(1 for r in rows if r.reviewed_by is not None)
    edited = sum(1 for r in rows if r.edited)
    return {
        "days": days,
        "n": total,
        "hallucination_flag_rate": round(halluc / total, 3) if total else 0,
        "teacher_review_rate": round(reviewed / total, 3) if total else 0,
        "edit_rate": round(edited / total, 3) if total else 0,
    }


def checkin_engagement(db: Session, *, days: int = 30) -> Dict[str, Any]:
    """일일 활성 학생 + 평균 체크인 수."""
    cutoff = _cutoff(days)
    rows = db.execute(
        select(CheckIn.student_id_hashed, func.count(CheckIn.id))
        .where(CheckIn.timestamp >= cutoff)
        .group_by(CheckIn.student_id_hashed)
    ).all()
    n_students = len(rows)
    total_checkins = sum(int(c) for _, c in rows)
    return {
        "days": days,
        "unique_students": n_students,
        "total_checkins": total_checkins,
        "avg_checkins_per_student": round(total_checkins / n_students, 2) if n_students else 0,
    }


def system_health(db: Session) -> Dict[str, Any]:
    """대시보드 종합."""
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "escalation_latency_7d": escalation_latency(db, days=7),
        "risk_distribution_7d": risk_distribution(db, days=7),
        "safety_incidents_7d": safety_incidents(db, days=7),
        "summary_quality_30d": summary_quality(db, days=30),
        "checkin_engagement_30d": checkin_engagement(db, days=30),
    }
