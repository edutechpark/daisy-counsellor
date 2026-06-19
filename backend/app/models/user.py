"""User — 학생/교사/관리자 계정.

설계:
- 학교 발급 이메일 기반 로그인 (NEIS SSO 연동은 Phase 2).
- role: student | teacher | admin.
- student의 경우 student_id_hashed 컬럼이 학생 익명 식별자 (RiskEvent/CheckIn/EscalationCase 키).
- 모든 비밀번호는 bcrypt로 해시.
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class UserRole(str, Enum):
    STUDENT = "student"
    TEACHER = "teacher"   # 전문상담교사
    ADMIN = "admin"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False, default=UserRole.STUDENT.value)
    display_name: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    # 학생 한정 — 익명 식별자 (다른 테이블 FK 역할)
    student_id_hashed: Mapped[Optional[str]] = mapped_column(String(128), nullable=True, index=True)
    # 학생 한정 — 학년/학교 (RBAC·세그멘트)
    grade: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    school_code: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    disabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
