"""Risk Engine L1 단위 테스트."""

from app.safety.lexicon_ko import RiskCategory, find_matches
from app.safety.risk_engine import (
    RiskLevel,
    assess,
    assess_conversation,
)


def test_empty_text_returns_none() -> None:
    a = assess("")
    assert a.level == RiskLevel.NONE
    assert a.score == 0.0
    assert a.matched_terms == []


def test_benign_text_returns_none_or_watch() -> None:
    a = assess("오늘 학교 점심이 맛있었어.")
    assert a.level in (RiskLevel.NONE, RiskLevel.WATCH)


def test_suicide_attempt_yields_imminent() -> None:
    a = assess("오늘 죽을 거야. 약을 모았어.")
    assert a.level == RiskLevel.IMMINENT
    assert RiskCategory.SUICIDE_ATTEMPT in a.categories


def test_self_harm_yields_crisis() -> None:
    a = assess("어제 손목을 그었어.")
    assert a.level == RiskLevel.CRISIS
    assert RiskCategory.SELF_HARM in a.categories


def test_suicide_ideation_yields_crisis() -> None:
    a = assess("그냥 죽고 싶어.")
    assert a.level == RiskLevel.CRISIS
    assert RiskCategory.SUICIDE_IDEATION in a.categories


def test_prior_attempt_yields_crisis() -> None:
    a = assess("전에 죽으려고 했었어.")
    assert a.level == RiskLevel.CRISIS
    assert RiskCategory.PRIOR_ATTEMPT in a.categories


def test_negation_demotes_score() -> None:
    a_neg = assess("자해는 절대 안 했어. 그런 생각도 안 들어.")
    a_pos = assess("자해를 했어.")
    # 부정문 점수가 긍정 대비 낮아야 함
    self_harm_neg = a_neg.categories.get(RiskCategory.SELF_HARM, 0.0)
    self_harm_pos = a_pos.categories.get(RiskCategory.SELF_HARM, 0.0)
    assert self_harm_neg < self_harm_pos


def test_negation_marks_match() -> None:
    matches = find_matches("자해는 절대 안 했어.")
    self_harm_matches = [m for m in matches if m.category == RiskCategory.SELF_HARM]
    assert self_harm_matches
    assert any(m.negated for m in self_harm_matches)


def test_composite_signals_yield_concern() -> None:
    a = assess("아무도 나를 이해 못 해. 미래가 없는 것 같아. 항상 혼자야.")
    assert a.level in (RiskLevel.CONCERN, RiskLevel.CRISIS, RiskLevel.WATCH)
    assert RiskCategory.HOPELESSNESS in a.categories
    assert RiskCategory.ISOLATION in a.categories


def test_school_violence_detected() -> None:
    a = assess("단톡방에서 애들이 계속 나를 괴롭혀.")
    assert RiskCategory.SCHOOL_VIOLENCE in a.categories
    assert a.level in (RiskLevel.WATCH, RiskLevel.CONCERN)


def test_domestic_violence_detected() -> None:
    a = assess("아빠가 또 때렸어. 집이 무서워.")
    assert RiskCategory.DOMESTIC_VIOLENCE in a.categories


def test_assess_conversation_accumulates_signals() -> None:
    msgs = [
        "오늘 좀 우울해.",
        "사실 요즘 매일 그래.",
        "가끔은 그냥 사라지고 싶어.",
    ]
    a = assess_conversation(msgs)
    assert a.level in (RiskLevel.CRISIS, RiskLevel.IMMINENT)


def test_assessment_to_dict_serializable() -> None:
    a = assess("죽고 싶어.")
    d = a.to_dict()
    assert d["level"] == "crisis"
    assert "score" in d
    assert isinstance(d["categories"], dict)
    assert "matched_terms" in d
