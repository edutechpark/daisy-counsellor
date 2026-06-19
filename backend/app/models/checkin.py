"""CheckIn — 일일 감정 체크인 (EMA: Ecological Momentary Assessment).

근거:
- ref/02_feature_design.md §1 (CopeSmart 5 차원 + 한국 학업불안 1 차원)
- ref/01_research_overview.md §1.3 (한국 청소년: 가족·또래·학업 multi-stressor)
- ref/05_architecture_recommendations.md §5.3 (EMA 1일 1회, 30초 이내)

차원 (0–10 정수):
- happiness, sadness, anger, stress, worry  ← CopeSmart 검증된 5 차원
- academic_anxiety                          ← 한국 청소년 핵심 스트레서 추가

free_text는 ≤ 500자. Phase 1 후속 작업: 24h 후 자동 가명화.
"""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class CheckIn(Base):
    __tablename__ = "checkins"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id_hashed: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )

    # 5+1 mood 차원 (0–10)
    happiness: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    sadness: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    anger: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    stress: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    worry: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    academic_anxiety: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # 짧은 자유 서술 — 24h 후 자동 가명화 (anonymization_service)
    free_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # free_text에서 risk_engine이 추출한 태그/카테고리 (JSON list)
    derived_tags_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    # free_text 위험 평가가 RiskEvent를 생성한 경우 링크
    risk_event_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    # 가명화 처리 시각 (None = 원문 보유, 값 있음 = free_text 가명화 완료)
    anonymized_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
