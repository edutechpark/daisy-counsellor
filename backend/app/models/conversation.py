"""Conversation/Message — 챗봇 대화 세션.

설계:
- Conversation = 하나의 대화 세션 (sliding window이 아닌 명시적 시작/종료).
- Message = 단일 발화 (role: user | assistant | system).
- assistant 메시지는 위험 메타데이터를 같이 저장:
    * risk_level: 해당 turn에서 측정된 user 메시지의 risk
    * was_canned_crisis: LLM이 아닌 검증된 스크립트로 응답했는지
    * llm_model / llm_tokens_in / llm_tokens_out: 추적·비용
- 메시지 본문은 24h 후 가명화 대상 (Phase 1 가명화 서비스에서 확장).
"""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id_hashed: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    last_message_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    closed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("conversations.id"), nullable=False, index=True
    )
    role: Mapped[str] = mapped_column(String(16), nullable=False)  # user | assistant | system
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )
    # 안전 메타데이터 (assistant 메시지)
    risk_level: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    was_canned_crisis: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    # LLM 추적
    llm_provider: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    llm_model: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    llm_tokens_in: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    llm_tokens_out: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    # 가명화
    anonymized_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
