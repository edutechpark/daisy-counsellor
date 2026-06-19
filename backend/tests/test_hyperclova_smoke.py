"""HyperCLOVA X provider smoke test — API 키 없으면 skip."""

import os

import pytest


@pytest.fixture(autouse=True)
def _reset(monkeypatch):
    monkeypatch.delenv("COUNSELLOR_LLM_PROVIDER", raising=False)


def test_hyperclova_requires_api_key(monkeypatch) -> None:
    monkeypatch.delenv("COUNSELLOR_HCX_API_KEY", raising=False)
    from app.services.llm.hyperclova_provider import HyperClovaProvider
    with pytest.raises(RuntimeError, match="API_KEY"):
        HyperClovaProvider()


def test_hyperclova_factory_route(monkeypatch) -> None:
    monkeypatch.setenv("COUNSELLOR_LLM_PROVIDER", "hyperclova")
    monkeypatch.setenv("COUNSELLOR_HCX_API_KEY", "test-key")
    from app.services.llm.factory import get_provider
    p = get_provider()
    assert p.name == "hyperclova"


@pytest.mark.skipif(
    not os.environ.get("COUNSELLOR_HCX_API_KEY"),
    reason="HyperCLOVA API key 미설정",
)
def test_hyperclova_live_call(monkeypatch) -> None:
    """실제 API 호출 — 키 있을 때만 (CI에선 skip)."""
    from app.services.llm.base import ChatTurn
    from app.services.llm.hyperclova_provider import HyperClovaProvider
    p = HyperClovaProvider()
    result = p.complete(
        system="너는 친절한 한국어 AI 도우미야.",
        turns=[ChatTurn(role="user", content="안녕!")],
        max_tokens=50,
    )
    assert result.content
    assert result.provider == "hyperclova"
