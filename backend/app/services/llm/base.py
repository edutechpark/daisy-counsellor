"""LLMProvider 추상 인터페이스."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class ChatTurn:
    role: str        # "system" | "user" | "assistant"
    content: str


@dataclass
class LLMResult:
    content: str
    provider: str
    model: str
    tokens_in: Optional[int] = None
    tokens_out: Optional[int] = None
    finish_reason: Optional[str] = None


class LLMProvider(ABC):
    name: str = "abstract"

    @abstractmethod
    def complete(
        self,
        *,
        system: str,
        turns: List[ChatTurn],
        max_tokens: int = 400,
        temperature: float = 0.4,
    ) -> LLMResult:
        ...
