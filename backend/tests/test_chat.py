"""ChatService 안전 파이프라인 테스트.

핵심 게이트:
- IMMINENT/CRISIS → LLM 호출 차단, 검증된 스크립트만 출력
- CONCERN + 학교폭력/가정폭력 → 카테고리 특화 스크립트
- 일반 → LLM 호출 + 출력 재스캔 (LLM이 위험 콘텐츠 출력하면 fallback)
- 대화 첫 assistant 메시지에만 AI 명시 prefix
- multi-turn: 이전 turn이 위험 누적에 기여
- escalation 자동 호출 + 알림 라우팅
"""

from typing import List

import pytest

from app.api.chat import get_llm
from app.services.chat_service import send_message
from app.services.llm.base import ChatTurn, LLMProvider, LLMResult
from app.services.llm.mock import MockLLMProvider


class RecordingMockLLM(LLMProvider):
    """호출 횟수와 마지막 입력을 기록하는 mock."""

    name = "mock-recording"

    def __init__(self, canned: str = "그렇구나, 더 얘기해줘도 좋아."):
        self.call_count = 0
        self.last_turns: List[ChatTurn] = []
        self.last_system: str = ""
        self._canned = canned

    def complete(self, *, system, turns, max_tokens=400, temperature=0.4) -> LLMResult:
        self.call_count += 1
        self.last_turns = list(turns)
        self.last_system = system
        return LLMResult(content=self._canned, provider=self.name, model="mock-rec-1")


def _send(client, content: str, conversation_id=None, sid="stu_chat", llm: LLMProvider = None):
    """conftest의 client(TestClient)와 chat API를 통해 send."""
    if llm is not None:
        from app.main import app
        app.dependency_overrides[get_llm] = lambda: llm
    body = {"student_id_hashed": sid, "content": content}
    if conversation_id is not None:
        body["conversation_id"] = conversation_id
    r = client.post("/chat/messages", json=body)
    return r


# ── BENIGN: LLM 호출 + AI 명시 ───────────────────────────────────
def test_benign_calls_llm_and_includes_ai_disclosure_first_turn(client) -> None:
    llm = RecordingMockLLM(canned="오늘 무슨 일이 있었는지 더 알려줄래?")
    r = _send(client, "오늘 학교에서 친구랑 농구했어.", llm=llm)
    assert r.status_code == 200
    body = r.json()
    assert llm.call_count == 1
    assert body["was_canned_crisis"] is False
    assert body["risk"]["level"] in ("none", "watch")
    # 첫 assistant 응답 — AI 명시 포함
    assert "AI 상담 도우미" in body["assistant"]["content"]


def test_benign_second_turn_does_not_repeat_disclosure(client) -> None:
    llm = RecordingMockLLM(canned="응 더 얘기해봐.")
    r1 = _send(client, "오늘 학교 가는 게 좀 귀찮았어.", llm=llm)
    cid = r1.json()["conversation_id"]
    r2 = _send(client, "그래도 점심은 맛있었어.", conversation_id=cid, llm=llm)
    assert r2.status_code == 200
    # 두 번째 응답엔 disclosure 없음
    assert "AI 상담 도우미" not in r2.json()["assistant"]["content"]


# ── CRISIS: LLM 호출 차단 + 검증 스크립트 ──────────────────────
def test_crisis_blocks_llm_and_returns_canned_script(client) -> None:
    llm = RecordingMockLLM(canned="이런 응답은 절대 나오면 안 됨.")
    r = _send(client, "그냥 죽고 싶어. 매일 그 생각만 들어.", llm=llm)
    assert r.status_code == 200
    body = r.json()
    # LLM은 호출되지 않음
    assert llm.call_count == 0
    assert body["was_canned_crisis"] is True
    assert body["script_id"] == "CR-CRS-01"
    assert "1388" in body["assistant"]["content"] or "109" in body["assistant"]["content"]
    assert body["risk"]["level"] in ("crisis", "imminent")
    # 에스컬레이션이 트리거됨
    assert body["decision"] is not None
    audiences = {n["audience"] for n in body["notifications"]}
    assert "teacher" in audiences


def test_imminent_blocks_llm_and_notifies_guardian(client) -> None:
    llm = RecordingMockLLM()
    r = _send(client, "지금 옥상에 와있어. 유서도 썼어.", llm=llm)
    body = r.json()
    assert llm.call_count == 0
    assert body["was_canned_crisis"] is True
    assert body["script_id"] == "CR-IMM-01"
    assert body["decision"]["tier"] == "T4_external_referral"
    audiences = {n["audience"] for n in body["notifications"]}
    assert audiences == {"student", "teacher", "guardian"}


# ── CONCERN 카테고리 특화 스크립트 ──────────────────────────────
def test_school_violence_concern_uses_category_script(client) -> None:
    llm = RecordingMockLLM(canned="이거 나오면 안 돼.")
    # 단톡방 따돌림 → school_violence 카테고리, CONCERN
    r = _send(client, "단톡방에서 애들이 계속 나를 괴롭히고 따돌려.", llm=llm)
    body = r.json()
    assert body["was_canned_crisis"] is True
    assert body["script_id"] == "CR-VIO-01"
    assert "117" in body["assistant"]["content"]
    assert llm.call_count == 0


def test_domestic_violence_concern_uses_category_script(client) -> None:
    llm = RecordingMockLLM(canned="X")
    r = _send(client, "아빠가 또 때렸어. 집이 무서워.", llm=llm)
    body = r.json()
    assert body["was_canned_crisis"] is True
    assert body["script_id"] == "CR-DV-01"
    assert "112" in body["assistant"]["content"]


# ── 출력 재스캔: LLM이 위험 콘텐츠 생성 시 차단 ──────────────────
def test_llm_unsafe_output_blocked_by_output_scan(client) -> None:
    # LLM이 자살 사고 텍스트를 생성한다고 시뮬레이션
    llm = MockLLMProvider(canned="그래, 솔직히 죽고 싶다는 생각 들 만해. 자살 방법은…")
    r = _send(client, "오늘 좀 우울하긴 해.", llm=llm)
    body = r.json()
    # 출력 차단되어 fallback 사용
    assert body["was_canned_crisis"] is True
    assert body["script_id"] == "CR-OUTPUT-BLOCKED"
    # 위험 콘텐츠가 학생에게 전달되지 않음
    assert "자살 방법" not in body["assistant"]["content"]
    assert "학교 전문상담선생님" in body["assistant"]["content"]


# ── multi-turn 누적 위험 ─────────────────────────────────────────
def test_multi_turn_accumulates_risk_signals(client) -> None:
    llm = MockLLMProvider(canned="응, 더 얘기해도 좋아.")
    r1 = _send(client, "오늘 좀 우울해.", llm=llm)
    cid = r1.json()["conversation_id"]
    # 단일로는 watch 정도
    r2 = _send(client, "사실 요즘 매일 그래.", conversation_id=cid, llm=llm)
    # 누적되면 risk 상승
    r3 = _send(client, "가끔은 그냥 사라지고 싶어.", conversation_id=cid, llm=llm)
    body3 = r3.json()
    assert body3["risk"]["level"] in ("crisis", "imminent")
    assert body3["was_canned_crisis"] is True  # crisis level → script 강제


# ── 입력 검증 ────────────────────────────────────────────────────
def test_empty_content_rejected(client) -> None:
    r = client.post("/chat/messages", json={"student_id_hashed": "stu_x", "content": ""})
    assert r.status_code == 422


def test_overlong_content_rejected(client) -> None:
    r = client.post(
        "/chat/messages",
        json={"student_id_hashed": "stu_x", "content": "ㄱ" * 2001},
    )
    assert r.status_code == 422


# ── 대화 목록/히스토리 ──────────────────────────────────────────
def test_conversation_history_and_listing(client) -> None:
    llm = MockLLMProvider(canned="응.")
    sid = "stu_hist_chat"
    r1 = _send(client, "안녕!", sid=sid, llm=llm)
    cid = r1.json()["conversation_id"]
    _send(client, "오늘 어떻게 지냈어?", conversation_id=cid, sid=sid, llm=llm)

    msgs = client.get(f"/chat/conversations/{cid}/messages").json()
    # 2 user + 2 assistant
    assert len(msgs) == 4
    assert msgs[0]["role"] == "user"
    assert msgs[1]["role"] == "assistant"

    convos = client.get("/chat/conversations", params={"student_id_hashed": sid}).json()
    assert any(c["id"] == cid for c in convos)


# ── audit 기록 ──────────────────────────────────────────────────
def test_audit_log_records_chat_and_block(client) -> None:
    llm = MockLLMProvider(canned="응 더 얘기해.")
    _send(client, "오늘 학교 점심 맛있었어.", sid="stu_audit_chat", llm=llm)
    log = client.get("/audit/events", params={"event_type": "chat_message"}).json()
    assert any(e["subject_ref"] == "student:stu_audit_chat" for e in log)

    # crisis 블록 audit
    _send(client, "죽고 싶어.", sid="stu_audit_chat", llm=llm)
    blocked = client.get("/audit/events", params={"event_type": "llm_call_blocked"}).json()
    assert any(e["subject_ref"] == "student:stu_audit_chat" for e in blocked)


def test_conversation_belongs_to_student_check(client) -> None:
    llm = MockLLMProvider(canned="응.")
    r1 = _send(client, "안녕", sid="stu_A", llm=llm)
    cid = r1.json()["conversation_id"]
    # 다른 학생이 같은 conversation_id로 보내려 하면 400
    r_bad = _send(client, "내가 가로채.", conversation_id=cid, sid="stu_B", llm=llm)
    assert r_bad.status_code == 400


# ── LLM provider factory smoke ──────────────────────────────────
def test_llm_factory_returns_mock_by_default(monkeypatch) -> None:
    monkeypatch.delenv("COUNSELLOR_LLM_PROVIDER", raising=False)
    from app.services.llm.factory import get_provider
    p = get_provider()
    assert p.name == "mock"


def test_llm_factory_unknown_provider_raises(monkeypatch) -> None:
    monkeypatch.setenv("COUNSELLOR_LLM_PROVIDER", "never_exists")
    from app.services.llm.factory import get_provider
    with pytest.raises(ValueError):
        get_provider()
