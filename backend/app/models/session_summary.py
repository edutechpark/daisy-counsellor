"""SessionSummary — 대화 세션의 6 aspect 자동 요약 + 교사 검토.

근거: ref/02_feature_design.md §7 — MentalCLOUDS 패턴 (Symptom & History,
Patient Discovery, Reflecting) + 한국 학교 맥락에서 위험요인·개입권고 추가.

설계:
- aspects_json은 dict 직렬화. 6 필드: emotional_state, presenting_issue,
  risk_factors(list of dict), interventions_used, self_assessment, next_recommendation.
- LLM 생성 후 risk_factors는 *원문 직접 인용*만 허용 (hallucination 방어).
- 교사가 편집 가능 → reviewed_by/edited_at 기록.
- 학생은 본인 요약 열람 가능 (consent 정책에 따라).
"""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class SessionSummary(Base):
    __tablename__ = "session_summaries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("conversations.id"), nullable=False, unique=True, index=True
    )
    student_id_hashed: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    aspects_json: Mapped[str] = mapped_column(Text, nullable=False)
    llm_provider: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    llm_model: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    # 임상 검토
    reviewed_by: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    edited: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    # 위험 인용에서 hallucination 의심 사례 플래그
    hallucination_flag: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
