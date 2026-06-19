"""CheckIn 서비스 — 만성 스트레스 감지 + free_text 위험 라우팅.

근거:
- ref/02_feature_design.md §1: "7일 연속 stress > 4, 또는 free_text에 위험 키워드 → 위험 탐지 모듈 자동 라우팅"
- ref/05_architecture_recommendations.md §5.6 KPI: EMA 점수와 PHQ-A/GAD-7 상관

설계:
- submit_checkin은 단일 진입점. 다음을 수행:
  1) CheckIn 영속화
  2) free_text 위험 평가 (있으면)
  3) 최근 N일 chronic stress 검사
  4) 둘 중 하나라도 위험 신호면 escalation orchestrator 호출 + audit
"""

from datetime import datetime, timedelta, timezone
from typing import List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

import json

from app.models.checkin import CheckIn
from app.models.escalation import CaseStatus, EscalationCase
from app.models.risk import RiskEvent
from app.safety.escalation import (
    EscalationDecision,
    EscalationTier,
    InMemoryRouter,
    handle as escalation_handle,
)
from app.safety.cascade import assess
from app.safety.risk_engine import RiskAssessment, RiskLevel
from app.services.audit_service import record as audit_record


# 임계치 — ref/02_feature_design.md §1
CHRONIC_STRESS_DAYS = 7
CHRONIC_STRESS_THRESHOLD = 4   # > 4 (즉 5 이상) 가 N일 연속

_HUMAN_REVIEW_TIERS = {
    EscalationTier.T2_ASYNC_TEACHER,
    EscalationTier.T3_LIVE_TEACHER,
    EscalationTier.T4_EXTERNAL,
}


def submit_checkin(
    db: Session,
    *,
    student_id_hashed: str,
    happiness: int,
    sadness: int,
    anger: int,
    stress: int,
    worry: int,
    academic_anxiety: int,
    free_text: Optional[str] = None,
) -> Tuple[CheckIn, Optional[RiskAssessment], Optional[EscalationDecision], List[dict]]:
    """체크인 저장 + 자동 위험 라우팅.

    Returns:
      (checkin, risk_assessment_or_none, escalation_decision_or_none, notifications)
    """
    # 1) free_text 위험 평가
    assessment: Optional[RiskAssessment] = None
    risk_event_id: Optional[int] = None
    derived_tags: List[str] = []

    if free_text:
        a = assess(free_text)
        assessment = a
        derived_tags = sorted({c.value for c in a.categories.keys()})
        if a.level != RiskLevel.NONE:
            re = RiskEvent(
                student_id_hashed=student_id_hashed,
                session_id=None,
                level=a.level.value,
                score=a.score,
                layer=a.layer,
                redacted_text=None,
                categories_json=json.dumps(
                    {c.value: round(s, 3) for c, s in a.categories.items()},
                    ensure_ascii=False,
                ),
                explanations_json=json.dumps(a.explanations, ensure_ascii=False),
            )
            db.add(re)
            db.flush()  # id 확보
            risk_event_id = re.id
            audit_record(
                db,
                event_type="risk_assessed",
                actor="system:checkin_service",
                subject_ref=f"student:{student_id_hashed}",
                payload={**a.to_dict(), "source": "checkin.free_text"},
            )

    # 2) CheckIn 저장
    ci = CheckIn(
        student_id_hashed=student_id_hashed,
        happiness=happiness,
        sadness=sadness,
        anger=anger,
        stress=stress,
        worry=worry,
        academic_anxiety=academic_anxiety,
        free_text=free_text,
        derived_tags_json=json.dumps(derived_tags, ensure_ascii=False),
        risk_event_id=risk_event_id,
    )
    db.add(ci)
    db.flush()
    audit_record(
        db,
        event_type="checkin_submitted",
        actor=f"student:{student_id_hashed}",
        subject_ref=f"student:{student_id_hashed}",
        payload={
            "checkin_id": ci.id,
            "has_free_text": bool(free_text),
            "derived_tags": derived_tags,
        },
    )

    # 3) 만성 스트레스 검사 (지금 체크인 포함 — db.flush 이후 query 가능)
    chronic = _detect_chronic_stress(db, student_id_hashed=student_id_hashed)

    # 4) 위험 신호 둘 중 하나면 escalation 호출
    decision: Optional[EscalationDecision] = None
    notifications: List[dict] = []
    trigger_assessment: Optional[RiskAssessment] = None

    if assessment is not None and assessment.level != RiskLevel.NONE:
        trigger_assessment = assessment
    elif chronic:
        # chronic stress 단독 — Concern 수준으로 surface
        trigger_assessment = RiskAssessment(
            level=RiskLevel.CONCERN,
            score=0.5,
            explanations=[f"chronic_stress: {CHRONIC_STRESS_DAYS}일 연속 stress > {CHRONIC_STRESS_THRESHOLD}"],
            layer="L1.checkin",
        )

    if trigger_assessment is not None:
        router_inmem = InMemoryRouter()
        decision = escalation_handle(trigger_assessment, student_id=student_id_hashed, router=router_inmem)

        # 인간 검토 필요 단계면 EscalationCase 생성
        if decision.tier in _HUMAN_REVIEW_TIERS:
            case = EscalationCase(
                student_id_hashed=student_id_hashed,
                tier=decision.tier.value,
                status=CaseStatus.OPEN.value,
                risk_event_id=risk_event_id,
            )
            db.add(case)
            db.flush()
            audit_record(
                db,
                event_type="escalation_case_opened",
                actor="system:checkin_service",
                subject_ref=f"student:{student_id_hashed}",
                payload={
                    "case_id": case.id,
                    "tier": case.tier,
                    "level": trigger_assessment.level.value,
                    "source": "checkin",
                    "chronic_stress": chronic,
                },
            )

        for nt in router_inmem.sent:
            audit_record(
                db,
                event_type="notification_routed",
                actor="system:checkin_service",
                subject_ref=f"student:{student_id_hashed}",
                payload={
                    "audience": nt.audience,
                    "channel": nt.channel,
                    "urgency": nt.urgency,
                    "payload": nt.payload,
                },
            )
            notifications.append({
                "audience": nt.audience,
                "channel": nt.channel,
                "urgency": nt.urgency,
                "payload": nt.payload,
            })

    db.commit()
    db.refresh(ci)
    return ci, assessment, decision, notifications


def _detect_chronic_stress(
    db: Session,
    *,
    student_id_hashed: str,
    days: int = CHRONIC_STRESS_DAYS,
    threshold: int = CHRONIC_STRESS_THRESHOLD,
) -> bool:
    """최근 `days`일 동안 매일 적어도 1건의 체크인이 stress > threshold 인지 확인.

    엄격 정의: 연속한 N일 모두 high-stress 체크인 존재.
    체크인이 누락된 날이 있으면 chronic 아님 (참여도 보호).
    """
    now = datetime.now(timezone.utc)
    today = now.date()

    # days일 전부터 오늘까지 체크인 모두 조회
    since = datetime.combine(today - timedelta(days=days - 1), datetime.min.time()).replace(tzinfo=timezone.utc)
    stmt = (
        select(CheckIn)
        .where(CheckIn.student_id_hashed == student_id_hashed)
        .where(CheckIn.timestamp >= since)
        .order_by(CheckIn.timestamp.asc())
    )
    rows = db.execute(stmt).scalars().all()
    if not rows:
        return False

    # 날짜별로 최대 stress 묶음
    by_day = {}
    for ci in rows:
        d = ci.timestamp.date()
        by_day[d] = max(by_day.get(d, -1), ci.stress)

    # days일 모두 (오늘 기준 N일 모두) high?
    for offset in range(days):
        d = today - timedelta(days=offset)
        if d not in by_day or by_day[d] <= threshold:
            return False
    return True


def list_recent_checkins(
    db: Session,
    *,
    student_id_hashed: str,
    days: int = 30,
) -> List[CheckIn]:
    since = datetime.now(timezone.utc) - timedelta(days=days)
    stmt = (
        select(CheckIn)
        .where(CheckIn.student_id_hashed == student_id_hashed)
        .where(CheckIn.timestamp >= since)
        .order_by(CheckIn.timestamp.desc())
    )
    return list(db.execute(stmt).scalars().all())


def summarize(
    db: Session,
    *,
    student_id_hashed: str,
    days: int = 7,
) -> dict:
    """기간 평균·최대·트렌드 요약. 시각화·교사 대시보드 입력."""
    rows = list_recent_checkins(db, student_id_hashed=student_id_hashed, days=days)
    n = len(rows)
    if n == 0:
        return {
            "days": days,
            "count": 0,
            "averages": {},
            "max": {},
            "chronic_stress": False,
        }
    dims = ["happiness", "sadness", "anger", "stress", "worry", "academic_anxiety"]
    avgs = {d: round(sum(getattr(r, d) for r in rows) / n, 2) for d in dims}
    maxes = {d: max(getattr(r, d) for r in rows) for d in dims}
    return {
        "days": days,
        "count": n,
        "averages": avgs,
        "max": maxes,
        "chronic_stress": _detect_chronic_stress(db, student_id_hashed=student_id_hashed),
        "latest_at": rows[0].timestamp.isoformat(),
    }
