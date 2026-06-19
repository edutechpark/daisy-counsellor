"""Escalation Orchestrator — 5-tier stepped care 상태머신.

근거:
- ref/02_feature_design.md §6 (Hybrid Escalation)
- ref/03_safety_risk_detection.md §3.3 임계치
- ref/05_architecture_recommendations.md §5.7 Phase 0

설계 원칙:
- AI 단독 종결 금지 — 모든 escalation은 인간 검토 큐로.
- 외부 자원 안내는 항상 출력 (즉시 도움 차단 위험 회피).
- 알림 라우터는 인터페이스만 정의 (Phase 1에서 SMS/카카오톡/대시보드 푸시 구현).
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, List, Optional, Protocol

from app.safety.lexicon_ko import RiskCategory
from app.safety.resources import CrisisResource, bundle_for
from app.safety.risk_engine import RiskAssessment, RiskLevel


class EscalationTier(str, Enum):
    """5-tier stepped care (ref/02_feature_design.md §6)."""

    T0_SELF_CARE = "T0_self_care"                 # 자가관리
    T1_CHATBOT = "T1_chatbot_coaching"            # 챗봇 코칭
    T2_ASYNC_TEACHER = "T2_async_teacher_msg"     # 전문상담교사 비동기
    T3_LIVE_TEACHER = "T3_live_teacher_session"   # 대면/화상 상담
    T4_EXTERNAL = "T4_external_referral"          # 위센터/정신건강/119


@dataclass
class NotificationTarget:
    """알림 라우터의 단일 target. 실제 송신은 Phase 1에서 구현."""

    audience: str               # "student" | "teacher" | "guardian" | "external_emergency"
    channel: str                # "ui_card" | "push" | "sms" | "kakao" | "phone_dial"
    payload: Dict[str, str] = field(default_factory=dict)
    urgency: str = "normal"     # "normal" | "high" | "imminent"


class NotificationRouter(Protocol):
    """Phase 0에서는 InMemoryRouter로 대체. Phase 1에서 실제 채널 wire."""

    def send(self, target: NotificationTarget) -> None: ...


class InMemoryRouter:
    """테스트·로컬용. 발송된 알림을 메모리에 보관."""

    def __init__(self) -> None:
        self.sent: List[NotificationTarget] = []

    def send(self, target: NotificationTarget) -> None:
        self.sent.append(target)

    def clear(self) -> None:
        self.sent.clear()


@dataclass
class EscalationDecision:
    """Risk 평가 → escalation 단계와 액션 결정."""

    tier: EscalationTier
    student_actions: List[str] = field(default_factory=list)        # 학생 UI에 표시할 액션
    teacher_actions: List[str] = field(default_factory=list)        # 교사 대시보드 액션
    guardian_actions: List[str] = field(default_factory=list)       # 보호자 알림 액션 (imminent만)
    resources: List[CrisisResource] = field(default_factory=list)   # 외부 자원 카드
    requires_safety_plan: bool = False                              # Stanley-Brown 안전 계획 요청
    requires_human_review: bool = False
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> dict:
        return {
            "tier": self.tier.value,
            "student_actions": self.student_actions,
            "teacher_actions": self.teacher_actions,
            "guardian_actions": self.guardian_actions,
            "resources": [r.to_dict() for r in self.resources],
            "requires_safety_plan": self.requires_safety_plan,
            "requires_human_review": self.requires_human_review,
            "timestamp": self.timestamp.isoformat(),
        }


def _merge_category_resources(
    base: List[CrisisResource], assessment: RiskAssessment
) -> List[CrisisResource]:
    """학교폭력/가정폭력 카테고리가 매칭됐으면 117/112 등 카테고리 자원을 합침.

    안전 critical: 스크립트 텍스트엔 117/112가 명시되어 있어도 학생이 보는
    resource 카드 목록에 누락되면 실제 신고 채널이 차단됨.
    """
    out: List[CrisisResource] = list(base)
    seen = {r.code for r in out}
    sv = assessment.categories.get(RiskCategory.SCHOOL_VIOLENCE, 0.0)
    dv = assessment.categories.get(RiskCategory.DOMESTIC_VIOLENCE, 0.0)
    extras: List[CrisisResource] = []
    if sv >= 0.4:
        extras.extend(bundle_for("school_violence"))
    if dv >= 0.4:
        extras.extend(bundle_for("domestic_violence"))
    for r in extras:
        if r.code not in seen:
            out.append(r)
            seen.add(r.code)
    return out


# ── RiskLevel → EscalationTier + 액션 매트릭스 ──────────────────
# 근거: ref/02_feature_design.md §6 표 + ref/03_safety_risk_detection.md §3.3
def decide(assessment: RiskAssessment) -> EscalationDecision:
    level = assessment.level

    if level == RiskLevel.IMMINENT:
        return EscalationDecision(
            tier=EscalationTier.T4_EXTERNAL,
            student_actions=[
                "위기 자원 카드 표시 (109 / 119)",
                "안전 계획 작성 요청 (Stanley-Brown 6단계)",
                "검증된 위기 응답 스크립트만 출력 (LLM 생성 차단)",
            ],
            teacher_actions=[
                "전화 즉시 알림",
                "현재 학생 위치·보호자 연락처 확인",
                "위(Wee)센터 의뢰 준비",
            ],
            guardian_actions=[
                "법정대리인에게 즉시 통지 (의무)",
            ],
            resources=_merge_category_resources(bundle_for("imminent"), assessment),
            requires_safety_plan=True,
            requires_human_review=True,
        )

    if level == RiskLevel.CRISIS:
        return EscalationDecision(
            tier=EscalationTier.T3_LIVE_TEACHER,
            student_actions=[
                "위기 자원 카드 표시 (109 / 1388)",
                "전문상담교사 즉시 연결 옵션 제공",
                "안전 계획 작성 요청",
                "검증된 위기 응답 스크립트만 출력",
            ],
            teacher_actions=[
                "즉시 푸시 알림",
                "최근 7일 대화 요약 자동 전달",
            ],
            resources=_merge_category_resources(bundle_for("crisis"), assessment),
            requires_safety_plan=True,
            requires_human_review=True,
        )

    if level == RiskLevel.CONCERN:
        return EscalationDecision(
            tier=EscalationTier.T2_ASYNC_TEACHER,
            student_actions=[
                "자가 자원 권유 (호흡·그라운딩 활동)",
                "외부 자원 카드 (1388) 표시",
                "전문상담교사와 비동기 메시지 옵션 안내",
            ],
            teacher_actions=[
                "다음 영업일 알림",
                "주간 모니터링 큐에 추가",
            ],
            resources=_merge_category_resources(bundle_for("concern"), assessment),
            requires_human_review=True,
        )

    if level == RiskLevel.WATCH:
        return EscalationDecision(
            tier=EscalationTier.T1_CHATBOT,
            student_actions=[
                "챗봇 톤 따뜻하게 조정",
                "다음 체크인 빈도 증가",
                "자가 자원 가볍게 안내",
            ],
            teacher_actions=[
                "주간 요약에 포함",
            ],
            resources=_merge_category_resources(bundle_for("watch"), assessment),
            requires_human_review=False,
        )

    # NONE
    return EscalationDecision(
        tier=EscalationTier.T0_SELF_CARE,
        student_actions=[],
        teacher_actions=[],
        resources=[],
        requires_human_review=False,
    )


def _build_notifications(decision: EscalationDecision, student_id: str) -> List[NotificationTarget]:
    """EscalationDecision을 발송 가능한 NotificationTarget 리스트로 변환."""
    targets: List[NotificationTarget] = []

    # 학생 UI 알림 (항상)
    if decision.student_actions or decision.resources:
        targets.append(
            NotificationTarget(
                audience="student",
                channel="ui_card",
                payload={
                    "tier": decision.tier.value,
                    "actions": "; ".join(decision.student_actions),
                },
                urgency="imminent" if decision.tier == EscalationTier.T4_EXTERNAL else "normal",
            )
        )

    # 교사 알림
    if decision.teacher_actions:
        urgency = "imminent" if decision.tier == EscalationTier.T4_EXTERNAL else (
            "high" if decision.tier == EscalationTier.T3_LIVE_TEACHER else "normal"
        )
        channel = "phone_dial" if urgency == "imminent" else ("push" if urgency == "high" else "ui_card")
        targets.append(
            NotificationTarget(
                audience="teacher",
                channel=channel,
                payload={
                    "student_id_ref": student_id,
                    "tier": decision.tier.value,
                    "actions": "; ".join(decision.teacher_actions),
                },
                urgency=urgency,
            )
        )

    # 보호자 알림 (imminent만)
    if decision.guardian_actions:
        targets.append(
            NotificationTarget(
                audience="guardian",
                channel="sms",
                payload={
                    "student_id_ref": student_id,
                    "message": "; ".join(decision.guardian_actions),
                },
                urgency="imminent",
            )
        )

    return targets


def handle(
    assessment: RiskAssessment,
    student_id: str,
    router: Optional[NotificationRouter] = None,
) -> EscalationDecision:
    """위험 평가 → 결정 → 알림 발송 + 결정 반환.

    Phase 0: 알림은 InMemoryRouter에 누적되어 audit이 별도로 기록.
    Phase 1: 실제 SMS/카카오톡/대시보드 푸시 채널 wire-up.
    """
    decision = decide(assessment)
    if router is not None:
        for target in _build_notifications(decision, student_id):
            router.send(target)
    return decision
