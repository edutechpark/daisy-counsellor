"""불변 감사 로그 (Audit Log).

설계:
- INSERT only. UPDATE/DELETE 금지 (애플리케이션 레벨 — Phase 1에서 DB triggers/append-only 강제).
- 모든 위험 이벤트, escalation 결정, consent 변경, 데이터 접근을 기록.
- 미성년자 보호 + AI 기본법 (책임자·감독·기록 의무) 충족 인프라.
"""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    # 예: risk_assessed | escalation_decided | notification_sent | consent_granted | consent_revoked
    actor: Mapped[str] = mapped_column(String(64), nullable=False)
    # 예: system | student:<hashed> | teacher:<id>
    subject_ref: Mapped[Optional[str]] = mapped_column(String(128), nullable=True, index=True)
    # 예: student:<hashed_id> 또는 session:<id>
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    # JSON 직렬화된 페이로드 (PII는 가명화 후 저장)
