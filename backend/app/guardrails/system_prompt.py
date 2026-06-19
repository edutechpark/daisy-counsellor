"""시스템 프롬프트 로더 — system_prompt.md 단일 source-of-truth.

⚠️ system_prompt.md를 수정할 때 정책 변경이 있으면 변경 로그(audit)에 기록.
"""

from functools import lru_cache
from pathlib import Path


_PROMPT_PATH = Path(__file__).parent / "system_prompt.md"


@lru_cache(maxsize=1)
def system_prompt() -> str:
    if not _PROMPT_PATH.exists():
        # fallback — minimum-safe
        return (
            "너는 한국 초중고 학생을 돕는 AI 상담 도우미야. 친구·치료자가 아니다. "
            "진단·치료·자해·자살 정보를 절대 제공하지 않는다. 위기 시 즉시 사람 도움(109/1388)으로 연결한다."
        )
    return _PROMPT_PATH.read_text(encoding="utf-8")


AI_DISCLOSURE = "저는 AI 상담 도우미예요. 사람 상담선생님이 아니에요."
