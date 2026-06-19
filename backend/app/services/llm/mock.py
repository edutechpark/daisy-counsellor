"""MockLLMProvider — 결정론적 응답. 테스트·로컬 개발용 default."""

from typing import List, Optional

from app.services.llm.base import ChatTurn, LLMProvider, LLMResult


_BENIGN_REPLY = (
    "그렇구나, 그 마음이 느껴져. 조금 더 얘기해줘도 좋아. "
    "원한다면 짧은 호흡 활동을 같이 해볼 수도 있어."
)


class MockLLMProvider(LLMProvider):
    """기본은 무해한 공감 응답. canned 인자로 임의 응답 강제 가능 (테스트용)."""

    name = "mock"

    def __init__(self, canned: Optional[str] = None) -> None:
        self._canned = canned

    def complete(
        self,
        *,
        system: str,
        turns: List[ChatTurn],
        max_tokens: int = 400,
        temperature: float = 0.4,
    ) -> LLMResult:
        content = self._canned if self._canned is not None else _BENIGN_REPLY
        return LLMResult(
            content=content,
            provider=self.name,
            model="mock-1",
            tokens_in=sum(len(t.content) for t in turns) // 2,
            tokens_out=len(content) // 2,
            finish_reason="stop",
        )
