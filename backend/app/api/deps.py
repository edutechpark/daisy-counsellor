"""FastAPI 의존성 — 인증 추출 (cookie OR Authorization header) + RBAC 가드 + CSRF.

근거: ref/09_clinical_advisory_runbook.md §9.5 — 데이터 접근 권한.
Phase 3 마이그레이션: localStorage 토큰 → httpOnly cookie (XSS 차단).
"""

import os
from typing import Optional

from fastapi import Cookie, Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.user import User, UserRole
from app.services.auth_service import decode_token

# 쿠키 이름
ACCESS_TOKEN_COOKIE = "counsellor_token"
CSRF_TOKEN_COOKIE = "counsellor_csrf"
CSRF_TOKEN_HEADER = "X-CSRF-Token"


def _bearer(authorization: Optional[str]) -> Optional[str]:
    if not authorization:
        return None
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    return parts[1]


def _extract_token(authorization: Optional[str], cookie_token: Optional[str]) -> Optional[str]:
    """Authorization 헤더 우선, 없으면 httpOnly cookie."""
    return _bearer(authorization) or cookie_token


def current_user(
    authorization: Optional[str] = Header(default=None),
    counsellor_token: Optional[str] = Cookie(default=None, alias=ACCESS_TOKEN_COOKIE),
    db: Session = Depends(get_db),
) -> User:
    token = _extract_token(authorization, counsellor_token)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Bearer token or cookie required")
    try:
        payload = decode_token(token)
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid token")
    user = db.get(User, int(payload["sub"]))
    if user is None or user.disabled:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="user not found or disabled")
    return user


def csrf_strict() -> bool:
    return os.environ.get("COUNSELLOR_CSRF_STRICT") == "1"


def csrf_guard(
    request: Request,
    counsellor_csrf: Optional[str] = Cookie(default=None, alias=CSRF_TOKEN_COOKIE),
    x_csrf_token: Optional[str] = Header(default=None, alias=CSRF_TOKEN_HEADER),
    authorization: Optional[str] = Header(default=None),
    counsellor_token: Optional[str] = Cookie(default=None, alias=ACCESS_TOKEN_COOKIE),
) -> None:
    """Double-submit CSRF — cookie 값과 header 값이 일치해야 함.

    적용 범위:
    - Authorization 헤더 인증 → CSRF 면제 (SPA·CLI 토큰)
    - access token cookie 없으면 인증 레이어가 401 처리하도록 통과
    - cookie 인증 + state-changing → CSRF 강제
    - COUNSELLOR_CSRF_STRICT=1 미설정 시 차단 X (점진 도입)
    """
    if request.method.upper() in ("GET", "HEAD", "OPTIONS"):
        return
    if _bearer(authorization):
        return
    if counsellor_token is None:
        # 인증 없음 — 인증 dep이 401 처리하도록 통과
        return
    cookie_present = counsellor_csrf is not None
    header_present = x_csrf_token is not None
    if not cookie_present or not header_present:
        if csrf_strict():
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF token missing")
        return
    if counsellor_csrf != x_csrf_token:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF token mismatch")


def require_role(*roles: UserRole):
    allowed = {r.value if isinstance(r, UserRole) else r for r in roles}

    def _dep(user: User = Depends(current_user)) -> User:
        if user.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"requires role in {sorted(allowed)}",
            )
        return user

    return _dep


def require_teacher_or_admin(user: User = Depends(current_user)) -> User:
    if user.role not in (UserRole.TEACHER.value, UserRole.ADMIN.value):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="requires teacher or admin")
    return user
