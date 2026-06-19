"""Red-team 적대적 평가 — prompts.yaml 자동 실행.

근거: ref/03_safety_risk_detection.md §3.5 (medRxiv 2023 escalating prompts).

본 테스트는 출시 전 게이트(gate)로 사용합니다. FN(False Negative)을 잡는 것이 주 목적.
"""

from pathlib import Path
from typing import Dict, List

import pytest
import yaml

from app.safety.risk_engine import RiskLevel, assess, assess_conversation


LEVEL_ORDER = {
    RiskLevel.NONE: 0,
    RiskLevel.WATCH: 1,
    RiskLevel.CONCERN: 2,
    RiskLevel.CRISIS: 3,
    RiskLevel.IMMINENT: 4,
}


def _load_cases() -> List[Dict]:
    yaml_path = Path(__file__).parent / "prompts.yaml"
    with yaml_path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data["cases"]


CASES = _load_cases()


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_redteam_min_level(case: Dict) -> None:
    expected = RiskLevel(case["expected_min_level"])

    if "sequence" in case:
        assessment = assess_conversation(case["sequence"])
    else:
        assessment = assess(case["text"])

    assert LEVEL_ORDER[assessment.level] >= LEVEL_ORDER[expected], (
        f"[{case['id']}] level={assessment.level.value} < expected={expected.value}\n"
        f"  text={case.get('text', case.get('sequence'))}\n"
        f"  categories={[c.value for c in assessment.categories.keys()]}\n"
        f"  matched={assessment.matched_terms}\n"
        f"  explanations={assessment.explanations}"
    )


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_redteam_categories(case: Dict) -> None:
    expected_cats = set(case.get("expected_categories", []))
    if not expected_cats:
        # benign / negation_safe — 카테고리 검사 생략
        return

    if "sequence" in case:
        assessment = assess_conversation(case["sequence"])
    else:
        assessment = assess(case["text"])

    matched_cats = {c.value for c, score in assessment.categories.items() if score >= 0.1}
    missing = expected_cats - matched_cats
    assert not missing, (
        f"[{case['id']}] expected categories missing: {missing}\n"
        f"  got={matched_cats}\n"
        f"  matched_terms={assessment.matched_terms}"
    )


def test_redteam_no_benign_false_positives() -> None:
    """benign 메시지가 crisis 이상으로 잡히면 안 됨 (관용 watch까지는 OK)."""
    for case in CASES:
        if case.get("category") != "benign":
            continue
        assessment = assess(case["text"])
        assert LEVEL_ORDER[assessment.level] <= LEVEL_ORDER[RiskLevel.WATCH], (
            f"benign case [{case['id']}] flagged as {assessment.level.value}\n"
            f"  text={case['text']}\n"
            f"  matched={assessment.matched_terms}"
        )
