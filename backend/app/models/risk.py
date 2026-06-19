"""RiskEvent — 위험 평가 결과 저장.

설계: 평가 자체는 stateless (app.safety.risk_engine). 본 모델은 영속 기록용.
원문은 가명화 표현(`redacted_text`)만 저장. PII 원본은 별도 저장소(Phase 1).
"""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class RiskEvent(Base):
    __tablename__ = "risk_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )
    student_id_hashed: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    session_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    level: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    layer: Mapped[str] = mapped_column(String(8), nullable=False, default="L1")
    redacted_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    categories_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    explanations_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
