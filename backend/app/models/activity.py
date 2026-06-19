"""Activity — 자가 자원 활동 콘텐츠 (호흡/그라운딩/마음챙김).

근거:
- ref/02_feature_design.md §2 (3 트랙: 즉각 진정 · CBT · 마음챙김)
- WHO STARS 10세션 구조, NCT07333365 1분 segment.

콘텐츠는 코드 라이브러리(activity_library.py)로 관리.
완료 기록은 ActivityCompletion에 저장 (pre/post SUDS).
"""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class ActivityCompletion(Base):
    __tablename__ = "activity_completions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id_hashed: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    activity_code: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    duration_sec: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    pre_suds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    post_suds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
