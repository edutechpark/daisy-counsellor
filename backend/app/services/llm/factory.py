"""LLM provider factory — 환경변수로 선택."""

import os

from app.services.llm.base import LLMProvider
from app.services.llm.mock import MockLLMProvider


def get_provider() -> LLMProvider:
    name = (os.environ.get("COUNSELLOR_LLM_PROVIDER") or "mock").lower()
    model = os.environ.get("COUNSELLOR_LLM_MODEL")

    if name == "mock":
        return MockLLMProvider()
    if name in ("openai", "openai-compatible"):
        from app.services.llm.openai_provider import OpenAIProvider
        base_url = os.environ.get("COUNSELLOR_LLM_BASE_URL") or None
        return OpenAIProvider(model=model or "gpt-4o-mini", base_url=base_url)
    if name in ("hyperclova", "hcx", "clova"):
        from app.services.llm.hyperclova_provider import HyperClovaProvider
        return HyperClovaProvider(model=model)
    raise ValueError(f"unknown LLM provider: {name}")
