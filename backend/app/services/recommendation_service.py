"""Activity Recommendation — 체크인 mood 차원 → 활동 매칭 스코어링.

근거:
- ref/02_feature_design.md §1 (체크인) + §2 (활동), §4 (시험불안)
- ref/05_architecture_recommendations.md §5.6 KPI — pre/post SUDS 변화 측정.

설계:
- 학생의 최근 체크인 mood 차원을 활동 tags/track과 매칭.
- 강한 신호(7+)는 boost. 약한 신호(3 이하)는 무시.
- chronic stress (7일 연속) 검출 시 마음챙김·CBT 트랙 가중치 추가.
- 빈 체크인 이력 시 입문 활동 (box breathing, mindful breath) 추천.

확장 노트:
- Phase 3.5: activity completion 이력 학습 → 효과 본 활동 가중. SUDS pre→post Δ로.
- Phase 4: 협업 필터링 또는 contextual bandit.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.checkin import CheckIn
from app.services.activity_library import LIBRARY, Activity, ActivityTrack
from app.services.checkin_service import _detect_chronic_stress


@dataclass
class ActivityRecommendation:
    activity: Activity
    score: float
    reasons: List[str]

    def to_dict(self) -> dict:
        return {
            **self.activity.to_dict(),
            "score": round(self.score, 3),
            "reasons": self.reasons,
        }


# 입문 활동 (체크인 이력 없을 때 default)
_DEFAULT_RECOMMENDATIONS = ["box_breathing_4", "mindful_breath_10", "grounding_5_4_3_2_1"]


def _score_activity(activity: Activity, ci: CheckIn, chronic: bool) -> tuple:
    score = 0.0
    reasons: List[str] = []
    tags = set(activity.tags)
    track = activity.track

    # 스트레스가 높으면 즉각 진정 트랙 우선
    if ci.stress >= 6:
        if track == ActivityTrack.CALM_NOW or "stress" in tags:
            boost = ci.stress / 10 * 1.0
            score += boost
            reasons.append(f"스트레스 {ci.stress}/10")

    # 걱정·슬픔이 높으면 마음챙김/CBT
    severe_emotion = max(ci.worry, ci.sadness)
    if severe_emotion >= 6:
        if "anxiety" in tags or "depression" in tags or track == ActivityTrack.MINDFULNESS:
            boost = severe_emotion / 10 * 0.9
            score += boost
            if ci.worry >= 6:
                reasons.append(f"걱정 {ci.worry}/10")
            if ci.sadness >= 6:
                reasons.append(f"슬픔 {ci.sadness}/10")

    # 학업 불안 → 시험불안 트랙 강력 boost
    if ci.academic_anxiety >= 6:
        if track == ActivityTrack.TEST_ANXIETY:
            boost = ci.academic_anxiety / 10 * 1.5
            score += boost
            reasons.append(f"학업 불안 {ci.academic_anxiety}/10")

    # 행복 낮음 → 행동활성화 / CBT
    if ci.happiness <= 4:
        if "behavioral_activation" in tags or track == ActivityTrack.CBT:
            boost = (10 - ci.happiness) / 10 * 0.8
            score += boost
            reasons.append(f"낮은 행복 {ci.happiness}/10")

    # 분노가 높으면 그라운딩
    if ci.anger >= 6:
        if "grounding" in tags or "self_soothing" in tags:
            boost = ci.anger / 10 * 0.7
            score += boost
            reasons.append(f"분노 {ci.anger}/10")

    # chronic stress → 마음챙김 + body awareness (강한 boost — 만성 신호 우선)
    if chronic:
        if track == ActivityTrack.MINDFULNESS:
            score += 1.0
            reasons.append("7일 연속 만성 스트레스 감지 — 마음챙김 권장")

    return score, reasons


def recommend_activities(
    db: Session,
    *,
    student_id_hashed: str,
    top_k: int = 3,
) -> List[ActivityRecommendation]:
    latest = db.execute(
        select(CheckIn)
        .where(CheckIn.student_id_hashed == student_id_hashed)
        .order_by(CheckIn.timestamp.desc())
        .limit(1)
    ).scalar_one_or_none()

    if latest is None:
        # 체크인 이력 없음 — 입문 활동
        return [
            ActivityRecommendation(
                activity=LIBRARY[code],
                score=1.0,
                reasons=["입문 권장 — 체크인을 시작하면 맞춤 추천이 가능해요"],
            )
            for code in _DEFAULT_RECOMMENDATIONS[:top_k]
        ]

    chronic = _detect_chronic_stress(db, student_id_hashed=student_id_hashed)

    scored: List[ActivityRecommendation] = []
    for code, activity in LIBRARY.items():
        s, reasons = _score_activity(activity, latest, chronic)
        if s > 0:
            scored.append(ActivityRecommendation(activity=activity, score=s, reasons=reasons))

    scored.sort(key=lambda r: r.score, reverse=True)
    if not scored:
        # 모든 mood가 양호 — 가벼운 마음챙김 추천
        return [
            ActivityRecommendation(
                activity=LIBRARY["mindful_breath_10"],
                score=0.5,
                reasons=["상태 양호 — 일상 유지 활동"],
            )
        ]
    return scored[:top_k]
