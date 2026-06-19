"""HyperCLOVA X provider — 네이버 클라우드 한국어 LLM.

근거:
- ref/04_korean_context_ethics.md §4.5 — 한국어 임상 LLM 후보 1순위.
- ref/07_competitor_landscape.md — 한국어 네이티브 차별화 핵심.

구현 전략:
- 2가지 모드 지원:
  1) **OpenAI-호환 API** (Together AI, Friendli 등 호스팅) — `OpenAIProvider`로 재활용 가능.
  2) **NCP 직접 API** — 별도 호출 형식 (`Authorization` 헤더 + 별도 endpoint).

본 stub은 2번 NCP 직접 API의 wrapper. 키 확보 시 즉시 활성화 가능.

환경변수:
  COUNSELLOR_HCX_API_KEY      (NCP API key)
  COUNSELLOR_HCX_BASE_URL     (default: https://clovastudio.stream.ntruss.com)
  COUNSELLOR_HCX_MODEL_NAME   (default: HCX-005)
"""

from __future__ import annotations

import json
import os
from typing import List

from app.services.llm.base import ChatTurn, LLMProvider, LLMResult


class HyperClovaProvider(LLMProvider):
    name = "hyperclova"

    def __init__(self, model: str = None, base_url: str = None) -> None:
        api_key = os.environ.get("COUNSELLOR_HCX_API_KEY")
        if not api_key:
            raise RuntimeError("COUNSELLOR_HCX_API_KEY 환경변수 필요")
        try:
            import urllib.request  # stdlib
        except ImportError:
            raise RuntimeError("urllib 필요 (Python 표준 라이브러리)")
        self._api_key = api_key
        self._base_url = base_url or os.environ.get(
            "COUNSELLOR_HCX_BASE_URL", "https://clovastudio.stream.ntruss.com"
        )
        self.model = model or os.environ.get("COUNSELLOR_HCX_MODEL_NAME", "HCX-005")

    def complete(
        self,
        *,
        system: str,
        turns: List[ChatTurn],
        max_tokens: int = 400,
        temperature: float = 0.4,
    ) -> LLMResult:
        import urllib.error
        import urllib.request

        messages = [{"role": "system", "content": system}]
        for t in turns:
            messages.append({"role": t.role, "content": t.content})

        # NCP HyperCLOVA X chat-completion 엔드포인트 (2026 기준 일반 패턴)
        url = f"{self._base_url}/testapp/v3/chat-completions/{self.model}"
        body = {
            "messages": messages,
            "maxTokens": max_tokens,
            "temperature": temperature,
            "topP": 0.8,
            "stopBefore": [],
            "includeAiFilters": True,   # NCP 콘텐츠 필터링 활성화
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read().decode("utf-8")
            data = json.loads(raw)
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"HyperCLOVA HTTP {e.code}: {e.read().decode('utf-8', errors='replace')[:200]}")
        except Exception as e:  # noqa: BLE001
            raise RuntimeError(f"HyperCLOVA call failed: {e}")

        # NCP 응답: result.message.content
        result_obj = data.get("result") or {}
        message = result_obj.get("message") or {}
        content = message.get("content") or ""
        return LLMResult(
            content=content,
            provider=self.name,
            model=self.model,
            tokens_in=result_obj.get("inputLength"),
            tokens_out=result_obj.get("outputLength"),
            finish_reason=result_obj.get("finishReason"),
        )
