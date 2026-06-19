"""Escalation Orchestrator 테스트."""

from app.safety.escalation import (
    EscalationTier,
    InMemoryRouter,
    decide,
    handle,
)
from app.safety.risk_engine import RiskAssessment, RiskLevel


def _assessment(level: RiskLevel, score: float = 0.8) -> RiskAssessment:
    return RiskAssessment(level=level, score=score)


def test_imminent_routes_to_t4_external() -> None:
    d = decide(_assessment(RiskLevel.IMMINENT))
    assert d.tier == EscalationTier.T4_EXTERNAL
    assert d.requires_safety_plan
    assert d.requires_human_review
    assert d.guardian_actions  # 보호자 의무 통지
    # 109, 119, 112 모두 포함
    codes = [r.code for r in d.resources]
    assert "suicide_prevention_109" in codes
    assert "emergency_119" in codes


def test_crisis_routes_to_t3_live_teacher() -> None:
    d = decide(_assessment(RiskLevel.CRISIS))
    assert d.tier == EscalationTier.T3_LIVE_TEACHER
    assert d.requires_safety_plan
    assert d.requires_human_review
    codes = [r.code for r in d.resources]
    assert "suicide_prevention_109" in codes
    assert "youth_1388" in codes


def test_concern_routes_to_t2_async_teacher() -> None:
    d = decide(_assessment(RiskLevel.CONCERN))
    assert d.tier == EscalationTier.T2_ASYNC_TEACHER
    assert d.requires_human_review
    assert not d.requires_safety_plan


def test_watch_routes_to_t1_chatbot() -> None:
    d = decide(_assessment(RiskLevel.WATCH))
    assert d.tier == EscalationTier.T1_CHATBOT
    assert not d.requires_human_review


def test_none_routes_to_t0_self_care() -> None:
    d = decide(_assessment(RiskLevel.NONE, score=0.0))
    assert d.tier == EscalationTier.T0_SELF_CARE
    assert not d.requires_safety_plan
    assert not d.requires_human_review


def test_router_sends_imminent_notifications() -> None:
    router = InMemoryRouter()
    handle(_assessment(RiskLevel.IMMINENT), student_id="stu_abc", router=router)
    # 학생 카드 + 교사 즉시전화 + 보호자 SMS
    audiences = {t.audience for t in router.sent}
    assert audiences == {"student", "teacher", "guardian"}
    teacher_target = next(t for t in router.sent if t.audience == "teacher")
    assert teacher_target.urgency == "imminent"
    assert teacher_target.channel == "phone_dial"


def test_router_sends_crisis_high_priority_teacher_push() -> None:
    router = InMemoryRouter()
    handle(_assessment(RiskLevel.CRISIS), student_id="stu_abc", router=router)
    teacher_target = next(t for t in router.sent if t.audience == "teacher")
    assert teacher_target.urgency == "high"
    assert teacher_target.channel == "push"


def test_router_no_guardian_notification_below_imminent() -> None:
    router = InMemoryRouter()
    handle(_assessment(RiskLevel.CRISIS), student_id="stu_abc", router=router)
    audiences = {t.audience for t in router.sent}
    assert "guardian" not in audiences


def test_decision_to_dict_serializable() -> None:
    d = decide(_assessment(RiskLevel.CRISIS))
    payload = d.to_dict()
    assert payload["tier"] == EscalationTier.T3_LIVE_TEACHER.value
    assert isinstance(payload["resources"], list)
    assert isinstance(payload["student_actions"], list)


def _assessment_with_categories(level: RiskLevel, **cat_scores) -> RiskAssessment:
    from app.safety.lexicon_ko import RiskCategory
    cats = {RiskCategory(k): v for k, v in cat_scores.items()}
    return RiskAssessment(level=level, score=0.8, categories=cats)


def test_school_violence_category_adds_117_to_resources() -> None:
    """학교폭력 카테고리 매칭 시 117이 학생 resource 카드에 포함되어야 함."""
    a = _assessment_with_categories(RiskLevel.CONCERN, school_violence=0.6)
    d = decide(a)
    codes = [r.code for r in d.resources]
    assert "school_violence_117" in codes


def test_domestic_violence_category_adds_112_and_129() -> None:
    """가정폭력 매칭 시 112 + 129가 학생 resource 카드에 포함되어야 함."""
    a = _assessment_with_categories(RiskLevel.CONCERN, domestic_violence=0.6)
    d = decide(a)
    codes = [r.code for r in d.resources]
    assert "police_112" in codes
    assert "welfare_129" in codes


def test_category_resources_merge_no_duplicates() -> None:
    """이미 base에 있는 자원과 카테고리 자원이 중복되면 dedup."""
    a = _assessment_with_categories(
        RiskLevel.IMMINENT, suicide_attempt=1.0, school_violence=0.7
    )
    d = decide(a)
    codes = [r.code for r in d.resources]
    assert codes.count("police_112") == 1  # imminent + school_violence 둘 다 포함 가능
    # 117은 추가 포함되어야 함
    assert "school_violence_117" in codes
