"""OpenAI 호환 provider — gpt-4o-mini default.

설치: pip install -e ".[openai]"
환경변수:
  OPENAI_API_KEY
  COUNSELLOR_LLM_MODEL (선택, default: gpt-4o-mini)

대안 provider도 OpenAI 호환 API를 노출하면 본 클래스로 사용 가능
(예: Together, Groq, vLLM). HyperCLOVA X 도입 시 별도 provider 클래스 추가.
"""

import os
from typing import List

from app.services.llm.base import ChatTurn, LLMProvider, LLMResult


class OpenAIProvider(LLMProvider):
    name = "openai"

    def __init__(self, model: str = "gpt-4o-mini", base_url: str = None) -> None:
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY 환경변수 필요")
        try:
            from openai import OpenAI  # type: ignore
        except ImportError as e:
            raise RuntimeError("openai 패키지 미설치. pip install openai") from e
        self._client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = model

    def complete(
        self,
        *,
        system: str,
        turns: List[ChatTurn],
        max_tokens: int = 400,
        temperature: float = 0.4,
    ) -> LLMResult:
        messages = [{"role": "system", "content": system}]
        for t in turns:
            messages.append({"role": t.role, "content": t.content})

        resp = self._client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        choice = resp.choices[0]
        usage = getattr(resp, "usage", None)
        return LLMResult(
            content=choice.message.content or "",
            provider=self.name,
            model=self.model,
            tokens_in=getattr(usage, "prompt_tokens", None) if usage else None,
            tokens_out=getattr(usage, "completion_tokens", None) if usage else None,
            finish_reason=choice.finish_reason,
        )
