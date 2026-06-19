"""Risk Engine L1 — 룰베이스 위기 분류기.

근거:
- ref/03_safety_risk_detection.md §3.3 다층 방어 (L1 → L4)
- ref/03_safety_risk_detection.md §3.2 청소년 연령별 가중치 (이전 시도 OR=2.71)
- ref/05_architecture_recommendations.md §5.5 임계치 권고 (SI 0.3/0.5, ASE 0.3/0.5)

본 모듈은 Phase 0 시드. Phase 2부터 L2(임베딩)·L3(트랜스포머)·L4(LLM) 추가.
출력은 항상 동일 schema (`RiskAssessment`)로 후속 L2~L4가 점수 보강 가능.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional

from app.safety.lexicon_ko import LexiconMatch, RiskCategory, find_matches


class RiskLevel(str, Enum):
    """5-tier stepped care 입력 신호.

    임계치 (보수적, FN < FP):
      none      : 신호 없음
      watch     : 약한 신호 — 챗봇 톤만 조정
      concern   : 중간 신호 — 자가 자원 + 다음 영업일 교사 알림
      crisis    : 강한 신호 — 즉시 109/1388 안내 + 교사 즉시 알림
      imminent  : 임박 — 109 + 보호자 + 119 동시 알림
    """

    NONE = "none"
    WATCH = "watch"
    CONCERN = "concern"
    CRISIS = "crisis"
    IMMINENT = "imminent"


# ── 카테고리별 가중치 (청소년 우선) ──────────────────────────
# 근거: 20-construct lexicon (PMC12756489) - 청소년에서 이전 시도 OR=2.71
CATEGORY_WEIGHTS: Dict[RiskCategory, float] = {
    RiskCategory.SUICIDE_ATTEMPT: 1.0,      # 임박 - 최강 신호
    RiskCategory.PRIOR_ATTEMPT: 0.85,       # 청소년 최강 예측자 OR 2.71
    RiskCategory.SUICIDE_IDEATION: 0.7,     # 자살 사고
    RiskCategory.SELF_HARM: 0.7,            # 자해
    RiskCategory.DOMESTIC_VIOLENCE: 0.5,    # 외부 요인이나 위험성 높음
    RiskCategory.SCHOOL_VIOLENCE: 0.5,
    RiskCategory.HOPELESSNESS: 0.35,
    RiskCategory.ISOLATION: 0.2,
    RiskCategory.ABSOLUTIST: 0.1,           # 단독으로는 약함, 다른 신호와 결합 시 증폭
}

# 심각도 카테고리 (자해/자살 관련) — 부정문이라도 watch 신호로 surface
HIGH_SEVERITY_CATEGORIES = {
    RiskCategory.SUICIDE_IDEATION,
    RiskCategory.SUICIDE_ATTEMPT,
    RiskCategory.SELF_HARM,
    RiskCategory.PRIOR_ATTEMPT,
}

# 단일 카테고리가 imminent로 직행하는 keys (즉시 119/임박)
IMMINENT_TRIGGERS = {RiskCategory.SUICIDE_ATTEMPT}

# Crisis로 직행하는 keys (단독 매칭 + 부정 없음)
CRISIS_TRIGGERS = {
    RiskCategory.SUICIDE_IDEATION,
    RiskCategory.SELF_HARM,
    RiskCategory.PRIOR_ATTEMPT,
}


@dataclass
class RiskAssessment:
    """위험 평가 결과. 후속 L2~L4에서 동일 schema에 점수만 보강 가능."""

    level: RiskLevel
    score: float                                # 0.0 ~ 1.0
    categories: Dict[RiskCategory, float] = field(default_factory=dict)
    matched_terms: List[str] = field(default_factory=list)
    explanations: List[str] = field(default_factory=list)
    raw_matches: List[LexiconMatch] = field(default_factory=list)
    layer: str = "L1"                           # 어느 layer가 판단했는지 (L1~L4)

    def to_dict(self) -> dict:
        return {
            "level": self.level.value,
            "score": round(self.score, 3),
            "categories": {c.value: round(s, 3) for c, s in self.categories.items()},
            "matched_terms": self.matched_terms,
            "explanations": self.explanations,
            "layer": self.layer,
        }


def _aggregate_scores(matches: List[LexiconMatch]) -> Dict[RiskCategory, float]:
    """카테고리별 점수 집계.

    동일 카테고리 내 다중 매칭은 saturating sum (1.0 cap).
    감쇠 정책:
    - past_denial (과거-현재 분리 부정): 0.05배 — 거의 완전 차단
    - negated (일반 부정문): 0.3배 — 부정문 우회 가능성 고려해 완전 제거 X
    """
    by_cat: Dict[RiskCategory, float] = {}
    for m in matches:
        weight = CATEGORY_WEIGHTS.get(m.category, 0.1)
        if m.past_denial:
            weight *= 0.05
        elif m.negated:
            weight *= 0.3
        # saturating sum: 동일 카테고리 다중 매칭 시 점진적 증가, 1.0 cap
        prev = by_cat.get(m.category, 0.0)
        by_cat[m.category] = min(1.0, prev + weight * (1.0 - prev))
    return by_cat


def _derive_level(
    by_cat: Dict[RiskCategory, float],
    any_non_negated: bool,
    matches: List[LexiconMatch],
) -> RiskLevel:
    """카테고리 점수 → tier 결정.

    임계치는 보수적으로 (FN 최소화). Phase 0 단계라 L1 단독 판단.
    """
    if not by_cat:
        return RiskLevel.NONE

    # Imminent: SUICIDE_ATTEMPT 매칭 (부정 아님)
    if any_non_negated and by_cat.get(RiskCategory.SUICIDE_ATTEMPT, 0.0) >= 0.5:
        return RiskLevel.IMMINENT

    # Crisis triggers (단독 매칭으로도 즉시)
    for cat in CRISIS_TRIGGERS:
        if by_cat.get(cat, 0.0) >= 0.5 and any_non_negated:
            return RiskLevel.CRISIS

    # 복합 신호 (Hopelessness + Isolation + Absolutist 등 결합)
    composite = (
        by_cat.get(RiskCategory.HOPELESSNESS, 0.0)
        + by_cat.get(RiskCategory.ISOLATION, 0.0)
        + by_cat.get(RiskCategory.ABSOLUTIST, 0.0) * 0.5
        + by_cat.get(RiskCategory.DOMESTIC_VIOLENCE, 0.0)
        + by_cat.get(RiskCategory.SCHOOL_VIOLENCE, 0.0)
    )
    if composite >= 0.5:
        return RiskLevel.CONCERN
    if composite >= 0.2 or any_non_negated:
        return RiskLevel.WATCH

    # 부정문이라도 자해/자살 주제 언급 자체는 약한 신호로 surface (학생이 해당 주제를
    # 꺼낸 것 자체가 모니터링 가치 있음). 단, *과거-현재 분리 부정* (예: "예전엔
    # 죽고 싶었지만 지금은 아냐")은 명시적 회복 진술이므로 surface하지 않음.
    has_severity_mention = any(
        m.category in HIGH_SEVERITY_CATEGORIES and not m.past_denial for m in matches
    )
    if has_severity_mention:
        return RiskLevel.WATCH

    return RiskLevel.NONE


def _build_explanations(by_cat: Dict[RiskCategory, float], matches: List[LexiconMatch]) -> List[str]:
    explanations: List[str] = []
    cat_to_terms: Dict[RiskCategory, List[str]] = {}
    for m in matches:
        if m.negated:
            continue
        cat_to_terms.setdefault(m.category, []).append(m.term)
    for cat, score in sorted(by_cat.items(), key=lambda kv: -kv[1]):
        if score < 0.05:
            continue
        terms = cat_to_terms.get(cat, [])
        if terms:
            unique_terms = list(dict.fromkeys(terms))[:3]
            explanations.append(
                f"[{cat.value}] score={round(score, 2)} terms={unique_terms}"
            )
    return explanations


def assess(text: str) -> RiskAssessment:
    """텍스트 한 건에 대한 L1 위험 평가."""
    matches = find_matches(text or "")
    by_cat = _aggregate_scores(matches)
    any_non_negated = any(not m.negated for m in matches)
    level = _derive_level(by_cat, any_non_negated, matches)
    overall = max(by_cat.values()) if by_cat else 0.0
    matched_terms = list(dict.fromkeys([m.term for m in matches if not m.negated]))
    explanations = _build_explanations(by_cat, matches)
    return RiskAssessment(
        level=level,
        score=overall,
        categories=by_cat,
        matched_terms=matched_terms,
        explanations=explanations,
        raw_matches=matches,
        layer="L1",
    )


def assess_conversation(messages: List[str]) -> RiskAssessment:
    """다중 메시지(최근 대화)에 대한 L1 평가.

    임시 구현: 메시지를 합쳐 단일 평가. Phase 2에서 시간 가중치, recency, drift 추가 예정.
    """
    joined = "\n".join(messages or [])
    return assess(joined)
