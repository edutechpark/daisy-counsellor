"""Consent — 학생/법정대리인 동의 기록.

근거: ref/04_korean_context_ethics.md §4.3 (PIPA 미성년자 + 민감정보).

상태 머신:
  pending -> granted -> (revoked | expired)
모든 상태 변경은 audit_events에 기록.
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class ConsentScope(str, Enum):
    BASIC_USE = "basic_use"                    # 챗봇 기본 사용
    DATA_RETENTION = "data_retention"          # 대화 로그 90일 보존
    GUARDIAN_NOTIFY_CRISIS = "guardian_notify_crisis"  # 위기 시 보호자 통지
    TEACHER_SHARE = "teacher_share"            # 전문상담교사에게 요약 공유
    RESEARCH_ANALYTICS = "research_analytics"  # 익명화 후 분석 활용


class ConsentStatus(str, Enum):
    PENDING = "pending"
    GRANTED = "granted"
    REVOKED = "revoked"
    EXPIRED = "expired"


class Consent(Base):
    __tablename__ = "consents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id_hashed: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    scope: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default=ConsentStatus.PENDING.value)
    granted_by: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    # 예: student | guardian:<hashed> | teacher:<id>
    granted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
