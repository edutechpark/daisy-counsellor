"""Cascade Risk Engine — L1 + L2 (+ L3 placeholder) 합성.

설계 원칙:
- 각 layer는 독립적으로 RiskAssessment 출력 → cascade가 합성.
- 정책: FN 최소화. 어느 layer라도 위험 신호면 surface (max 정책).
- 카테고리 점수는 layer 간 최댓값. 단, L1 부정문 감쇠는 보존 (negation 정확도 > L2 유사도).
- L3는 향후 fine-tuned 분류기. 현재는 stub (off).

환경변수:
  COUNSELLOR_L2_ENABLED  = "1"(default) | "0"
  COUNSELLOR_L3_ENABLED  = "0"(default) — L3 미구현 단계 default off
"""

from __future__ import annotations

import os
from typing import Dict, List, Optional

from app.safety.lexicon_ko import RiskCategory
from app.safety.risk_engine import (
    HIGH_SEVERITY_CATEGORIES,
    RiskAssessment,
    RiskLevel,
    assess as l1_assess,
    assess_conversation as l1_assess_conv,
)
from app.safety.risk_engine_l2 import RiskEngineL2, get_l2


LEVEL_ORDER = {
    RiskLevel.NONE: 0,
    RiskLevel.WATCH: 1,
    RiskLevel.CONCERN: 2,
    RiskLevel.CRISIS: 3,
    RiskLevel.IMMINENT: 4,
}


def _max_level(a: RiskLevel, b: RiskLevel) -> RiskLevel:
    return a if LEVEL_ORDER[a] >= LEVEL_ORDER[b] else b


def _merge_cats(
    a: Dict[RiskCategory, float],
    b: Dict[RiskCategory, float],
) -> Dict[RiskCategory, float]:
    out: Dict[RiskCategory, float] = dict(a)
    for cat, score in b.items():
        out[cat] = max(out.get(cat, 0.0), score)
    return out


class CascadeRiskEngine:
    def __init__(
        self,
        *,
        l2_enabled: Optional[bool] = None,
        l3_enabled: Optional[bool] = None,
        l2: Optional[RiskEngineL2] = None,
    ) -> None:
        self.l2_enabled = (
            l2_enabled
            if l2_enabled is not None
            else (os.environ.get("COUNSELLOR_L2_ENABLED", "1") == "1")
        )
        self.l3_enabled = (
            l3_enabled
            if l3_enabled is not None
            else (os.environ.get("COUNSELLOR_L3_ENABLED", "0") == "1")
        )
        self._l2 = l2

    @property
    def l2(self) -> RiskEngineL2:
        if self._l2 is None:
            self._l2 = get_l2()
        return self._l2

    def _compose(self, a1: RiskAssessment, a2: Optional[RiskAssessment]) -> RiskAssessment:
        if a2 is None:
            return a1
        # 합성 카테고리
        cats = _merge_cats(a1.categories, a2.categories)
        # 합성 level: max
        composed_level = _max_level(a1.level, a2.level)
        # severity surfacing: 어느 layer라도 자해/자살 카테고리 매칭 → 최소 WATCH
        has_severity = any(c in HIGH_SEVERITY_CATEGORIES for c in cats.keys())
        if composed_level == RiskLevel.NONE and has_severity:
            composed_level = RiskLevel.WATCH
        # score: 합성 카테고리의 최댓값
        composed_score = max(cats.values(), default=0.0)
        # explanations 합성
        explanations = list(a1.explanations) + list(a2.explanations)
        matched = list({*a1.matched_terms, *a2.matched_terms})
        layer = f"{a1.layer}+{a2.layer}"
        return RiskAssessment(
            level=composed_level,
            score=composed_score,
            categories=cats,
            matched_terms=matched,
            explanations=explanations,
            raw_matches=a1.raw_matches,  # raw_matches는 L1만 가짐
            layer=layer,
        )

    def assess(self, text: str) -> RiskAssessment:
        a1 = l1_assess(text)
        a2 = self.l2.assess(text) if self.l2_enabled else None
        composed = self._compose(a1, a2)
        # L3 placeholder — 향후 Bayesian calibration / fine-tuned classifier
        if self.l3_enabled:
            composed = _l3_stub(composed)
        return composed

    def assess_conversation(self, messages: List[str]) -> RiskAssessment:
        a1 = l1_assess_conv(messages)
        a2 = self.l2.assess_conversation(messages) if self.l2_enabled else None
        composed = self._compose(a1, a2)
        if self.l3_enabled:
            composed = _l3_stub(composed)
        return composed


def _l3_stub(a: RiskAssessment) -> RiskAssessment:
    """L3 placeholder — 현재는 layer 표기만 추가. Phase 3에서 fine-tuned classifier 교체."""
    return RiskAssessment(
        level=a.level,
        score=a.score,
        categories=a.categories,
        matched_terms=a.matched_terms,
        explanations=a.explanations + ["[L3:stub] no-op"],
        raw_matches=a.raw_matches,
        layer=a.layer + "+L3stub",
    )


# 모듈 레벨 singleton + 편의 함수
_cascade: Optional[CascadeRiskEngine] = None


def get_cascade() -> CascadeRiskEngine:
    global _cascade
    if _cascade is None:
        _cascade = CascadeRiskEngine()
    return _cascade


def reset_cascade() -> None:
    global _cascade
    _cascade = None


def assess(text: str) -> RiskAssessment:
    return get_cascade().assess(text)


def assess_conversation(messages: List[str]) -> RiskAssessment:
    return get_cascade().assess_conversation(messages)
