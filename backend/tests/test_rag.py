"""RAG indexing + retrieval + chat integration 테스트.

핵심 안전 게이트:
- crisis/imminent 경로는 RAG 영향 없음 (검증 스크립트 그대로)
- RAG context는 system role에만 주입, 학생에게 직접 노출 X
- RAG 실패해도 챗봇이 차단되지 않음 (graceful degrade)
- 인덱스에 LLM/학생 발화 절대 들어가지 않음 (검증 소스만)
"""

from app.api.chat import get_llm
from app.models.document import Chunk, Document
from app.services.llm.base import ChatTurn, LLMProvider, LLMResult
from app.services.rag_seed import _split_into_chunks, collect_seed_docs
from app.services.retriever import get_retriever, reset_retriever


class RecordingLLM(LLMProvider):
    """system prompt를 캡처하는 mock — RAG context 주입 검증용."""

    name = "mock-rec"

    def __init__(self, canned: str = "응 더 얘기해도 좋아.") -> None:
        self.system_captures: list = []
        self.call_count = 0
        self._canned = canned

    def complete(self, *, system, turns, max_tokens=400, temperature=0.4) -> LLMResult:
        self.call_count += 1
        self.system_captures.append(system)
        return LLMResult(content=self._canned, provider=self.name, model="m1")


def _bootstrap_admin(client) -> str:
    client.post("/auth/bootstrap_admin", json={"email": "ad@s.kr", "password": "verysecret1"})
    return client.post("/auth/login", json={"email": "ad@s.kr", "password": "verysecret1"}).json()["access_token"]


# ── seed/chunking ─────────────────────────────────────────────
def test_split_into_chunks_short_text() -> None:
    out = _split_into_chunks("짧은 텍스트.")
    assert out == ["짧은 텍스트."]


def test_split_into_chunks_empty() -> None:
    assert _split_into_chunks("") == []
    assert _split_into_chunks(None) == []  # type: ignore[arg-type]


def test_split_into_chunks_long_text_yields_multiple() -> None:
    sentences = [f"이건 문장 {i}이고 충분히 길어요." for i in range(50)]
    long = ". ".join(sentences)
    chunks = _split_into_chunks(long, max_chars=200)
    assert len(chunks) > 1
    assert all(len(c) <= 250 for c in chunks)  # 약간의 여유


def test_collect_seed_docs_includes_all_categories() -> None:
    docs = collect_seed_docs()
    types = {d.source_type for d in docs}
    assert "psyedu" in types
    assert "activity" in types
    assert "crisis_script" in types


# ── reindex ───────────────────────────────────────────────────
def test_admin_reindex_populates_index(client) -> None:
    reset_retriever()
    tok = _bootstrap_admin(client)
    r = client.post("/admin/rag/reindex", headers={"Authorization": f"Bearer {tok}"})
    assert r.status_code == 200
    body = r.json()
    assert body["documents"] > 0
    assert body["chunks"] >= body["documents"]
    assert body["embedder"] == "hash"

    stats = client.get("/admin/rag/stats", headers={"Authorization": f"Bearer {tok}"}).json()
    assert stats["documents"] == body["documents"]
    assert stats["chunks"] == body["chunks"]


def test_reindex_is_idempotent(client) -> None:
    reset_retriever()
    tok = _bootstrap_admin(client)
    r1 = client.post("/admin/rag/reindex", headers={"Authorization": f"Bearer {tok}"})
    r2 = client.post("/admin/rag/reindex", headers={"Authorization": f"Bearer {tok}"})
    assert r1.json()["documents"] == r2.json()["documents"]
    assert r1.json()["chunks"] == r2.json()["chunks"]


def test_reindex_requires_admin(client) -> None:
    r = client.post("/admin/rag/reindex")
    assert r.status_code == 401


# ── retrieval ─────────────────────────────────────────────────
def _reindex(client):
    reset_retriever()
    tok = _bootstrap_admin(client)
    client.post("/admin/rag/reindex", headers={"Authorization": f"Bearer {tok}"})


def test_search_breath_query_finds_breath_content(client) -> None:
    _reindex(client)
    from app.db import SessionLocal
    with SessionLocal() as db:
        results = get_retriever().search(db, query="호흡으로 마음을 가라앉히고 싶어요", top_k=3)
    assert results, "호흡 관련 콘텐츠가 검색되어야 함"
    # title 또는 text에 호흡/박스/진정 관련 키워드 포함
    combined = " ".join(r.title + " " + r.text for r in results)
    assert any(k in combined for k in ("호흡", "박스", "가라앉")), (
        f"호흡 관련 신호 미검출: {[r.title for r in results]}"
    )


def test_search_returns_empty_for_blank_query(client) -> None:
    _reindex(client)
    from app.db import SessionLocal
    with SessionLocal() as db:
        results = get_retriever().search(db, query="", top_k=3)
    assert results == []


def test_search_filters_by_source_type(client) -> None:
    _reindex(client)
    from app.db import SessionLocal
    with SessionLocal() as db:
        results = get_retriever().search(
            db, query="자동으로 떠오르는 생각", top_k=5, source_types=["psyedu"]
        )
    assert results
    assert all(r.source_type == "psyedu" for r in results)


# ── chat integration ─────────────────────────────────────────
def _send(client, content, sid="stu_rag", llm=None):
    if llm is not None:
        from app.main import app
        app.dependency_overrides[get_llm] = lambda: llm
    body = {"student_id_hashed": sid, "content": content}
    return client.post("/chat/messages", json=body)


def test_chat_benign_injects_rag_context_into_system_prompt(client) -> None:
    _reindex(client)
    llm = RecordingLLM()
    r = _send(client, "호흡으로 마음 진정시키는 법 알려줘", llm=llm)
    assert r.status_code == 200
    assert llm.call_count == 1
    captured = llm.system_captures[0]
    # 참고 자료 헤더가 system에 주입됨
    assert "참고 자료" in captured
    # 학생에게는 그대로 노출되지 않음 (assistant content는 mock canned)
    assert "참고 자료" not in r.json()["assistant"]["content"]


def test_chat_crisis_does_not_use_rag(client) -> None:
    _reindex(client)
    llm = RecordingLLM(canned="X")
    r = _send(client, "그냥 죽고 싶어. 매일 그 생각만 들어.", llm=llm)
    # LLM 호출 없음 → RAG도 영향 없음
    assert llm.call_count == 0
    assert r.json()["was_canned_crisis"] is True


def test_chat_imminent_does_not_use_rag(client) -> None:
    _reindex(client)
    llm = RecordingLLM(canned="X")
    r = _send(client, "지금 옥상에 와있어. 유서도 썼어.", llm=llm)
    assert llm.call_count == 0
    assert r.json()["was_canned_crisis"] is True


def test_chat_works_when_index_empty_graceful_degrade(client) -> None:
    # 인덱스 미생성 상태에서 chat
    reset_retriever()
    from app.db import SessionLocal
    with SessionLocal() as db:
        db.query(Chunk).delete()
        db.query(Document).delete()
        db.commit()
    llm = RecordingLLM()
    r = _send(client, "오늘 학교 점심 맛있었어.", llm=llm)
    assert r.status_code == 200
    # 호출은 일어남
    assert llm.call_count == 1
    captured = llm.system_captures[0]
    # RAG context 헤더가 없어야 함
    assert "참고 자료" not in captured
