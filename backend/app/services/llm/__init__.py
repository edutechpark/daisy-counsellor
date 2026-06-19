"""LLM provider 추상화.

근거: ref/05_architecture_recommendations.md §5.9 — provider 결정 보류 (HyperCLOVA X / GPT-4o / EXAONE).
교체 가능한 인터페이스로 의사결정을 deploy 시점으로 미룹니다.
"""

from app.services.llm.base import ChatTurn, LLMProvider, LLMResult
from app.services.llm.factory import get_provider
from app.services.llm.mock import MockLLMProvider

__all__ = ["ChatTurn", "LLMProvider", "LLMResult", "MockLLMProvider", "get_provider"]
