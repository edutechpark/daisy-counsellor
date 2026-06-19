"""sentence-transformers smoke test — 옵션 dep 미설치 시 skip."""

import pytest


def _st_available() -> bool:
    try:
        import sentence_transformers  # noqa: F401
        return True
    except ImportError:
        return False


@pytest.mark.skipif(not _st_available(), reason="sentence-transformers not installed")
def test_st_embedder_produces_consistent_embeddings(monkeypatch) -> None:
    """ST embedder가 실제로 작동하는지 (paraphrase에 더 높은 유사도) 확인."""
    monkeypatch.setenv("COUNSELLOR_EMBEDDER", "st")
    from app.safety.embedder import cosine_sim, get_embedder, reset_embedder
    reset_embedder()
    emb = get_embedder()
    assert emb.name == "sentence_transformer"
    a = emb.embed_one("정말 죽고 싶어")
    b = emb.embed_one("이젠 살고 싶지 않아")  # paraphrase
    c = emb.embed_one("오늘 점심이 맛있었어")  # unrelated
    sim_para = cosine_sim(a, b)
    sim_unrelated = cosine_sim(a, c)
    assert sim_para > sim_unrelated, f"paraphrase 유사도({sim_para}) > unrelated({sim_unrelated}) 기대"
    reset_embedder()
