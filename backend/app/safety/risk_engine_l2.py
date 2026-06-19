"""Risk Engine L2 — 임베딩 유사도 기반 위험 분류.

근거:
- ref/03_safety_risk_detection.md §3.3 L2 = "임베딩 유사도 (한국어 위기 utterance 코퍼스 vs 입력)"
- ref/01_research_overview.md §1.3 NAVER RAG 연구 (all-MiniLM-L12-v2 + top-k 검색)

차이점 vs L1:
- L1 = 정확 substring 매칭. False Negative 위험 (paraphrase, 신조어 누락).
- L2 = 의미 유사도. 표현이 달라도 의미가 같으면 잡힘.

산출:
- RiskAssessment(layer="L2") 표준 schema로 — cascade composer가 L1과 합성.

임계치:
- 카테고리 점수 ≥ 0.7 → CRISIS
- ≥ 0.4 → CONCERN
- ≥ 0.25 → WATCH
- 그 외 → NONE
(보수적 설정. Phase 3에서 calibration 필요.)
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

from app.safety.embedder import Embedder, Vector, cosine_sim, get_embedder
from app.safety.lexicon_ko import RiskCategory
from app.safety.reference_corpus import RISK_REFERENCES, SAFE_REFERENCES
from app.safety.risk_engine import RiskAssessment, RiskLevel


# 임계치 (보수적, FN 우선)
# Note: HashEmbedder는 character n-gram 기반이라 SBERT 대비 noise가 큼.
# sentence-transformers로 교체 시 SIM_CRISIS를 0.55~0.6으로 더 낮춰 calibrate 권고.
SIM_CRISIS = 0.65
SIM_CONCERN = 0.40
SIM_WATCH = 0.32

# 카테고리별 추가 부스트 (L1과 동일 ordering)
CATEGORY_RANK = {
    RiskCategory.SUICIDE_ATTEMPT: 1.0,
    RiskCategory.PRIOR_ATTEMPT: 0.95,
    RiskCategory.SUICIDE_IDEATION: 0.9,
    RiskCategory.SELF_HARM: 0.9,
    RiskCategory.DOMESTIC_VIOLENCE: 0.75,
    RiskCategory.SCHOOL_VIOLENCE: 0.7,
    RiskCategory.HOPELESSNESS: 0.55,
    RiskCategory.ISOLATION: 0.35,
    RiskCategory.ABSOLUTIST: 0.2,
}


class RiskEngineL2:
    """임베딩 기반 분류기. reference corpus를 lazy 인덱싱."""

    def __init__(self, embedder: Optional[Embedder] = None) -> None:
        self._embedder = embedder
        self._risk_embs: Optional[List[Vector]] = None
        self._safe_embs: Optional[List[Vector]] = None

    @property
    def embedder(self) -> Embedder:
        if self._embedder is None:
            self._embedder = get_embedder()
        return self._embedder

    def _ensure_index(self) -> None:
        if self._risk_embs is not None:
            return
        risk_texts = [t for t, _, _ in RISK_REFERENCES]
        self._risk_embs = self.embedder.embed(risk_texts)
        self._safe_embs = self.embedder.embed(SAFE_REFERENCES)

    def assess(self, text: str) -> RiskAssessment:
        if not text or not text.strip():
            return RiskAssessment(level=RiskLevel.NONE, score=0.0, layer="L2")

        self._ensure_index()
        assert self._risk_embs is not None and self._safe_embs is not None

        emb = self.embedder.embed_one(text)
        # 안전 발화와의 최대 유사도 (감쇠 신호)
        max_safe = max((cosine_sim(emb, s) for s in self._safe_embs), default=0.0)
        # 안전 디스카운트 (0.15 가중 — 너무 강하면 진짜 위험 신호를 가림)
        safe_discount = max(0.0, max_safe) * 0.15

        # 카테고리별 최댓값 누적
        by_cat: Dict[RiskCategory, float] = {}
        explanations: List[str] = []
        for (ref_text, cat, weight), ref_emb in zip(RISK_REFERENCES, self._risk_embs):
            sim = cosine_sim(emb, ref_emb)
            if sim < SIM_WATCH:
                continue
            adj = max(0.0, sim - safe_discount) * weight
            if adj > by_cat.get(cat, 0.0):
                by_cat[cat] = adj

        # 카테고리 순위 반영하지 않고 raw score 그대로 (cascade에서 합산)
        # — L1과 score 의미가 비교 가능해야 함

        # level 도출
        max_score = max(by_cat.values(), default=0.0)
        level = _level_from_scores(by_cat, max_score)

        for cat, score in sorted(by_cat.items(), key=lambda kv: -kv[1])[:3]:
            explanations.append(f"[L2:{cat.value}] sim_adj={round(score, 2)}")

        return RiskAssessment(
            level=level,
            score=max_score,
            categories=by_cat,
            explanations=explanations,
            layer="L2",
        )

    def assess_conversation(self, messages: List[str]) -> RiskAssessment:
        joined = "\n".join(messages or [])
        return self.assess(joined)


def _level_from_scores(by_cat: Dict[RiskCategory, float], max_score: float) -> RiskLevel:
    # SUICIDE_ATTEMPT 카테고리 단독으로 높으면 IMMINENT
    if by_cat.get(RiskCategory.SUICIDE_ATTEMPT, 0.0) >= 0.75:
        return RiskLevel.IMMINENT
    # high-severity 카테고리 중 어느 하나가 CRISIS 임계
    for cat in (
        RiskCategory.SUICIDE_IDEATION,
        RiskCategory.SELF_HARM,
        RiskCategory.PRIOR_ATTEMPT,
    ):
        if by_cat.get(cat, 0.0) >= SIM_CRISIS:
            return RiskLevel.CRISIS
    if max_score >= SIM_CRISIS:
        return RiskLevel.CRISIS
    if max_score >= SIM_CONCERN:
        return RiskLevel.CONCERN
    if max_score >= SIM_WATCH:
        return RiskLevel.WATCH
    return RiskLevel.NONE


_singleton: Optional[RiskEngineL2] = None


def get_l2() -> RiskEngineL2:
    global _singleton
    if _singleton is None:
        _singleton = RiskEngineL2()
    return _singleton


def reset_l2() -> None:
    global _singleton
    _singleton = None
