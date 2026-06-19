"""Auth scope helpers — JWT-derived student_id 우선, body fallback (Phase 2 전환).

설계 결정:
- 환경변수 COUNSELLOR_AUTH_STRICT=1 이면 인증 필수 + JWT student_id 강제.
- 기본(=0)에선 backward-compat: Authorization 헤더 있으면 JWT의 sid 사용,
  없으면 body의 student_id_hashed 사용 (테스트/legacy 호환).
- 학생이 다른 학생의 데이터 접근 시도 (sid mismatch) → 403.

근거: ref/04_korean_context_ethics.md §4.6 미성년자 보호 + ref/03 위험 탐지 정확도.
"""

from __future__ import annotations

import os
from typing import Optional

from fastapi import Header, HTTPException, status
from sqlalchemy.orm import Session

from app.models.user import User, UserRole
from app.services.auth_service import decode_token


def auth_strict() -> bool:
    return os.environ.get("COUNSELLOR_AUTH_STRICT") == "1"


def _bearer(authorization: Optional[str]) -> Optional[str]:
    if not authorization:
        return None
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    return parts[1]


def resolve_student_id(
    *,
    body_student_id: Optional[str],
    authorization: Optional[str],
    cookie_token: Optional[str] = None,
    db: Session,
) -> str:
    """body의 student_id_hashed와 JWT-derived sid를 합쳐 최종 식별자 결정.

    Token 소스: Authorization 헤더 우선, 없으면 httpOnly cookie.

    규칙:
    1. AUTH_STRICT=1: JWT 필수. user.role=student면 sid 강제. teacher/admin는 body로 임의 sid 가능.
    2. AUTH_STRICT=0 (기본):
       a. JWT 있으면: student role이면 sid 강제 (body와 다르면 403).
                     teacher/admin이면 body 우선, body 없으면 JWT의 sid.
       b. JWT 없으면: body 그대로 (legacy/test). body도 없으면 400.
    """
    token = _bearer(authorization) or cookie_token
    payload = None
    user: Optional[User] = None
    if token:
        try:
            payload = decode_token(token)
            user = db.get(User, int(payload["sub"]))
            if user is None or user.disabled:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid token")
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid token")

    if auth_strict():
        if user is None:
            raise HTTPException(status_code=401, detail="Bearer token required")
        if user.role == UserRole.STUDENT.value:
            if not user.student_id_hashed:
                raise HTTPException(status_code=403, detail="student has no sid")
            if body_student_id and body_student_id != user.student_id_hashed:
                raise HTTPException(status_code=403, detail="cannot act on behalf of other student")
            return user.student_id_hashed
        # teacher/admin can act on behalf
        if not body_student_id:
            raise HTTPException(status_code=400, detail="student_id_hashed required for teacher/admin")
        return body_student_id

    # Backward-compat
    if user is not None:
        if user.role == UserRole.STUDENT.value:
            if not user.student_id_hashed:
                raise HTTPException(status_code=403, detail="student has no sid")
            if body_student_id and body_student_id != user.student_id_hashed:
                raise HTTPException(status_code=403, detail="cannot act on behalf of other student")
            return user.student_id_hashed
        # teacher/admin
        if body_student_id:
            return body_student_id
        # teacher without body sid: fall back to teacher's id (rare; tests don't hit this)
        return user.student_id_hashed or f"user:{user.id}"

    # No token — pure backward-compat
    if not body_student_id:
        raise HTTPException(status_code=400, detail="student_id_hashed required")
    return body_student_id
