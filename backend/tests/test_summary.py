"""Session Summary 6 aspect + hallucination 방어 테스트."""

import json

from app.api.chat import get_llm
from app.api.summary import get_summary_llm
from app.services.llm.base import ChatTurn, LLMProvider, LLMResult
from app.services.summary_service import (
    SummaryAspects,
    _extract_json,
    _validate_risk_quotes,
    summarize_conversation,
)


class SummaryMockLLM(LLMProvider):
    name = "mock-summary"

    def __init__(self, response_payload: dict) -> None:
        self._payload = response_payload
        self.calls = 0

    def complete(self, *, system, turns, max_tokens=400, temperature=0.4) -> LLMResult:
        self.calls += 1
        # JSON 출력 ("```json ... ```" 일부러 wrap)
        body = "```json\n" + json.dumps(self._payload, ensure_ascii=False) + "\n```"
        return LLMResult(content=body, provider=self.name, model="m1")


def _bootstrap_teacher(client) -> str:
    client.post("/auth/bootstrap_admin", json={"email": "ad@s.kr", "password": "verysecret1"})
    tok = client.post("/auth/login", json={"email": "ad@s.kr", "password": "verysecret1"}).json()["access_token"]
    client.post(
        "/auth/register",
        headers={"Authorization": f"Bearer {tok}"},
        json={"email": "tch@s.kr", "password": "teacherpass1", "role": "teacher"},
    )
    return client.post("/auth/login", json={"email": "tch@s.kr", "password": "teacherpass1"}).json()["access_token"]


def _send_chat(client, content, conversation_id=None, sid="stu_sum"):
    body = {"student_id_hashed": sid, "content": content}
    if conversation_id is not None:
        body["conversation_id"] = conversation_id
    r = client.post("/chat/messages", json=body)
    return r


# ── helpers ──────────────────────────────────────────────────
def test_extract_json_with_fence() -> None:
    raw = "여기 결과:\n```json\n{\"emotional_state\": \"슬픔\"}\n```\n끝."
    assert _extract_json(raw) == {"emotional_state": "슬픔"}


def test_extract_json_without_fence() -> None:
    raw = "{\"emotional_state\": \"슬픔\", \"presenting_issue\": null}"
    assert _extract_json(raw) == {"emotional_state": "슬픔", "presenting_issue": None}


def test_extract_json_invalid_returns_none() -> None:
    assert _extract_json("no json here") is None
    assert _extract_json("") is None


def test_validate_risk_quotes_exact_match() -> None:
    aspects = SummaryAspects(risk_factors=[{"category": "suicide_ideation", "quote": "죽고 싶어"}])
    user = "오늘 정말 죽고 싶어. 너무 힘들어."
    assert not _validate_risk_quotes(aspects, user)
    assert "_hallucinated" not in aspects.risk_factors[0]


def test_validate_risk_quotes_hallucinated() -> None:
    aspects = SummaryAspects(risk_factors=[{"category": "suicide_ideation", "quote": "유서를 작성했어요"}])
    user = "오늘 정말 우울해."
    flag = _validate_risk_quotes(aspects, user)
    assert flag
    assert aspects.risk_factors[0].get("_hallucinated") is True


def test_validate_risk_quotes_empty_list() -> None:
    aspects = SummaryAspects(risk_factors=[])
    assert not _validate_risk_quotes(aspects, "아무거나")


# ── summarize end-to-end ─────────────────────────────────────
def test_summarize_conversation_generates_aspects(client) -> None:
    # 학생이 채팅 → 대화 생성
    from app.main import app
    chat_llm = SummaryMockLLM({"x": "y"})  # 실제론 chat에서 안 쓰이는 형태
    # chat용 mock LLM: 자유 응답
    from app.services.llm.mock import MockLLMProvider
    app.dependency_overrides[get_llm] = lambda: MockLLMProvider(canned="응 더 얘기해도 좋아.")

    r = _send_chat(client, "요즘 학교가 너무 힘들어. 친구도 없고.")
    cid = r.json()["conversation_id"]
    _send_chat(client, "잠도 잘 못 자.", conversation_id=cid)

    # summary LLM 따로 override
    summary_payload = {
        "emotional_state": "지치고 외로운 상태",
        "presenting_issue": "학업 부담 + 또래 고립",
        "risk_factors": [
            {"category": "isolation", "quote": "친구도 없고", "severity": "moderate"}
        ],
        "interventions_used": "공감 응답·추가 대화 제안",
        "self_assessment": None,
        "next_recommendation": "또래관계 활동 권유",
    }
    summary_llm = SummaryMockLLM(summary_payload)
    app.dependency_overrides[get_summary_llm] = lambda: summary_llm

    tok = _bootstrap_teacher(client)
    r = client.post(
        f"/summary/conversation/{cid}",
        headers={"Authorization": f"Bearer {tok}"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["aspects"]["emotional_state"] == "지치고 외로운 상태"
    assert body["aspects"]["risk_factors"][0]["category"] == "isolation"
    assert body["hallucination_flag"] is False


def test_summary_flags_hallucinated_quote(client) -> None:
    from app.main import app
    from app.services.llm.mock import MockLLMProvider
    app.dependency_overrides[get_llm] = lambda: MockLLMProvider(canned="응.")

    r = _send_chat(client, "오늘 평범했어.")
    cid = r.json()["conversation_id"]

    payload = {
        "emotional_state": "양호",
        "presenting_issue": None,
        "risk_factors": [
            {"category": "suicide_ideation", "quote": "지금 약을 다 먹을 거야", "severity": "high"}
        ],
        "interventions_used": None,
        "self_assessment": None,
        "next_recommendation": None,
    }
    app.dependency_overrides[get_summary_llm] = lambda: SummaryMockLLM(payload)

    tok = _bootstrap_teacher(client)
    r = client.post(
        f"/summary/conversation/{cid}",
        headers={"Authorization": f"Bearer {tok}"},
    )
    body = r.json()
    assert body["hallucination_flag"] is True
    # quote는 보존하나 _hallucinated 마커
    assert body["aspects"]["risk_factors"][0].get("_hallucinated") is True


def test_summary_requires_teacher_or_admin(client) -> None:
    from app.main import app
    from app.services.llm.mock import MockLLMProvider
    app.dependency_overrides[get_llm] = lambda: MockLLMProvider(canned="응.")
    _send_chat(client, "안녕")
    # 토큰 없이 401
    r = client.post("/summary/conversation/1")
    assert r.status_code == 401


def test_summary_idempotent_returns_existing(client) -> None:
    from app.main import app
    from app.services.llm.mock import MockLLMProvider
    app.dependency_overrides[get_llm] = lambda: MockLLMProvider(canned="응.")
    _send_chat(client, "안녕")
    cid = 1
    summary_payload = {
        "emotional_state": "양호", "presenting_issue": None, "risk_factors": [],
        "interventions_used": None, "self_assessment": None, "next_recommendation": None,
    }
    summary_llm = SummaryMockLLM(summary_payload)
    app.dependency_overrides[get_summary_llm] = lambda: summary_llm
    tok = _bootstrap_teacher(client)
    r1 = client.post(f"/summary/conversation/{cid}", headers={"Authorization": f"Bearer {tok}"})
    r2 = client.post(f"/summary/conversation/{cid}", headers={"Authorization": f"Bearer {tok}"})
    assert r1.status_code == r2.status_code == 200
    # 두 번째 호출은 LLM 호출 없이 캐시 반환
    assert summary_llm.calls == 1


def test_summary_edit(client) -> None:
    from app.main import app
    from app.services.llm.mock import MockLLMProvider
    app.dependency_overrides[get_llm] = lambda: MockLLMProvider(canned="응.")
    _send_chat(client, "오늘 좀 우울해.")
    summary_payload = {
        "emotional_state": "우울", "presenting_issue": "일상 우울", "risk_factors": [],
        "interventions_used": None, "self_assessment": None, "next_recommendation": None,
    }
    app.dependency_overrides[get_summary_llm] = lambda: SummaryMockLLM(summary_payload)
    tok = _bootstrap_teacher(client)
    gen = client.post("/summary/conversation/1", headers={"Authorization": f"Bearer {tok}"}).json()
    sid = gen["id"]
    edit = client.put(
        f"/summary/{sid}",
        headers={"Authorization": f"Bearer {tok}"},
        json={"emotional_state": "교사가 보강한 내용", "next_recommendation": "위클래스 의뢰"},
    )
    body = edit.json()
    assert body["edited"] is True
    assert body["aspects"]["emotional_state"] == "교사가 보강한 내용"
    assert body["reviewed_by"] is not None
