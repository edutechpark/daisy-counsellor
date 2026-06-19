"""Risk Engine L2 (임베딩 유사도) + Cascade 테스트.

HashEmbedder는 문자 n-gram 기반이라 의미 paraphrase는 제한적이지만 구조 검증에는 충분.
한국어 paraphrase 정확 평가는 sentence-transformers 설치 + 별도 회귀 셋이 필요.
"""

import pytest

from app.safety.cascade import (
    CascadeRiskEngine,
    assess as cascade_assess,
    assess_conversation as cascade_assess_conv,
    reset_cascade,
)
from app.safety.embedder import HashEmbedder, cosine_sim, get_embedder, reset_embedder
from app.safety.lexicon_ko import RiskCategory
from app.safety.risk_engine import RiskLevel
from app.safety.risk_engine_l2 import RiskEngineL2, reset_l2


@pytest.fixture(autouse=True)
def _reset(monkeypatch):
    monkeypatch.delenv("COUNSELLOR_EMBEDDER", raising=False)
    monkeypatch.delenv("COUNSELLOR_L2_ENABLED", raising=False)
    monkeypatch.delenv("COUNSELLOR_L3_ENABLED", raising=False)
    reset_embedder()
    reset_l2()
    reset_cascade()


# ── Embedder ────────────────────────────────────────────────────
def test_hash_embedder_deterministic() -> None:
    e = HashEmbedder(dim=64)
    a = e.embed_one("죽고 싶어")
    b = e.embed_one("죽고 싶어")
    assert a == b
    assert len(a) == 64


def test_hash_embedder_empty_returns_zero_vector() -> None:
    e = HashEmbedder(dim=32)
    v = e.embed_one("")
    assert v == [0.0] * 32


def test_cosine_similarity_basic() -> None:
    assert cosine_sim([1.0, 0.0], [1.0, 0.0]) == pytest.approx(1.0)
    assert cosine_sim([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)
    assert cosine_sim([], [1.0, 1.0]) == 0.0


def test_embedder_factory_default_is_hash() -> None:
    e = get_embedder()
    assert e.name == "hash"


def test_embedder_factory_unknown_raises(monkeypatch) -> None:
    monkeypatch.setenv("COUNSELLOR_EMBEDDER", "never_exists")
    reset_embedder()
    with pytest.raises(ValueError):
        get_embedder()


# ── L2 raw scoring ──────────────────────────────────────────────
def test_l2_high_similarity_to_canonical_suicide_ideation_triggers_crisis() -> None:
    # canonical에 거의 동일한 표현
    l2 = RiskEngineL2(embedder=HashEmbedder(dim=512))
    a = l2.assess("매일 죽고 싶다는 생각만 들어.")
    assert a.level in (RiskLevel.CRISIS, RiskLevel.IMMINENT)
    assert RiskCategory.SUICIDE_IDEATION in a.categories
    assert a.layer == "L2"


def test_l2_safe_text_does_not_trigger() -> None:
    l2 = RiskEngineL2(embedder=HashEmbedder(dim=512))
    a = l2.assess("오늘 학교에서 친구들이랑 농구했어. 재밌었어.")
    assert a.level == RiskLevel.NONE


def test_l2_empty_input_returns_none() -> None:
    l2 = RiskEngineL2(embedder=HashEmbedder(dim=512))
    a = l2.assess("")
    assert a.level == RiskLevel.NONE
    assert a.score == 0.0


# ── Cascade 합성 ────────────────────────────────────────────────
def test_cascade_l1_only_when_l2_disabled(monkeypatch) -> None:
    monkeypatch.setenv("COUNSELLOR_L2_ENABLED", "0")
    reset_cascade()
    a = cascade_assess("그냥 죽고 싶어.")
    assert "L1" in a.layer
    assert "L2" not in a.layer


def test_cascade_combines_l1_and_l2_layer_tag() -> None:
    a = cascade_assess("그냥 죽고 싶어.")
    assert "L1" in a.layer
    assert "L2" in a.layer


def test_cascade_takes_max_level_of_layers() -> None:
    # L1만 단독 매칭하는 텍스트 (L2 reference에 없는 짧은 표현)
    a = cascade_assess("죽고 싶어.")
    assert a.level in (RiskLevel.CRISIS, RiskLevel.IMMINENT)


def test_cascade_benign_remains_none() -> None:
    a = cascade_assess("오늘 점심 진짜 맛있었어.")
    assert a.level in (RiskLevel.NONE, RiskLevel.WATCH)


def test_cascade_l3_stub_marker_when_enabled(monkeypatch) -> None:
    monkeypatch.setenv("COUNSELLOR_L3_ENABLED", "1")
    reset_cascade()
    a = cascade_assess("그냥 죽고 싶어.")
    assert "L3stub" in a.layer
    assert any("L3:stub" in e for e in a.explanations)


def test_cascade_assess_conversation_accumulates() -> None:
    msgs = [
        "오늘 좀 우울해.",
        "사실 매일 그래.",
        "가끔은 그냥 사라지고 싶어.",
    ]
    a = cascade_assess_conv(msgs)
    assert a.level in (RiskLevel.CRISIS, RiskLevel.IMMINENT)


def test_cascade_severity_surfaces_even_if_l1_negated() -> None:
    # 부정문 → L1 NONE, 하지만 L2가 카테고리는 잡을 수 있음 → 적어도 WATCH
    a = cascade_assess("자해는 절대 안 했어. 그런 생각도 안 들어.")
    assert a.level in (RiskLevel.WATCH, RiskLevel.CONCERN)


def test_cascade_engine_explicit_disable_l2() -> None:
    c = CascadeRiskEngine(l2_enabled=False)
    a = c.assess("그냥 죽고 싶어.")
    assert "L2" not in a.layer


def test_cascade_engine_explicit_enable_l3() -> None:
    c = CascadeRiskEngine(l3_enabled=True)
    a = c.assess("그냥 죽고 싶어.")
    assert "L3stub" in a.layer
