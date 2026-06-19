import secrets
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import (
    ACCESS_TOKEN_COOKIE,
    CSRF_TOKEN_COOKIE,
    current_user,
    require_role,
)
from app.db import get_db
from app.models.user import User, UserRole
from app.services.audit_service import record as audit_record
from app.services.auth_service import (
    derive_student_id_hashed,
    hash_password,
    issue_token,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    role: str = Field(default=UserRole.STUDENT.value)
    display_name: Optional[str] = Field(default=None, max_length=64)
    grade: Optional[int] = Field(default=None, ge=1, le=12)
    school_code: Optional[str] = Field(default=None, max_length=32)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    role: str
    display_name: Optional[str]
    student_id_hashed: Optional[str]
    grade: Optional[int]
    school_code: Optional[str]


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: str
    user: UserOut


def _to_out(u: User) -> UserOut:
    return UserOut(
        id=u.id,
        email=u.email,
        role=u.role,
        display_name=u.display_name,
        student_id_hashed=u.student_id_hashed,
        grade=u.grade,
        school_code=u.school_code,
    )


@router.post("/register", response_model=UserOut)
def register(
    req: RegisterRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_role(UserRole.ADMIN)),
) -> UserOut:
    # role 검증
    try:
        UserRole(req.role)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"unknown role: {req.role}")

    existing = db.execute(select(User).where(User.email == req.email)).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(status_code=409, detail="email already registered")

    student_id = derive_student_id_hashed(req.email) if req.role == UserRole.STUDENT.value else None

    user = User(
        email=req.email,
        password_hash=hash_password(req.password),
        role=req.role,
        display_name=req.display_name,
        student_id_hashed=student_id,
        grade=req.grade,
        school_code=req.school_code,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    audit_record(
        db,
        event_type="user_registered",
        actor=f"admin:{actor.id}",
        subject_ref=f"user:{user.id}",
        payload={"role": user.role, "email": user.email},
    )
    return _to_out(user)


def _set_auth_cookies(response: Response, token: str, exp_seconds: int) -> str:
    """httpOnly access token + non-httpOnly CSRF token 쿠키 설정.

    환경변수:
      COUNSELLOR_COOKIE_SECURE  HTTPS 강제 (default 1)
      COUNSELLOR_COOKIE_SAMESITE  lax (default) | none (크로스도메인) | strict
        - 크로스도메인 배포 (프론트=vercel, 백엔드=render) 시 "none" + secure=True 필수

    Returns: CSRF token (클라이언트가 X-CSRF-Token 헤더로 echo 해야 함).
    """
    import os
    secure_cookies = os.environ.get("COUNSELLOR_COOKIE_SECURE", "1") == "1"
    samesite = os.environ.get("COUNSELLOR_COOKIE_SAMESITE", "lax").lower()
    if samesite not in ("lax", "none", "strict"):
        samesite = "lax"
    csrf_token = secrets.token_urlsafe(32)
    # access token — httpOnly, 클라이언트 JS가 읽을 수 없음 (XSS 방어)
    response.set_cookie(
        key=ACCESS_TOKEN_COOKIE,
        value=token,
        max_age=exp_seconds,
        httponly=True,
        secure=secure_cookies,
        samesite=samesite,
        path="/",
    )
    # CSRF token — 클라이언트 JS가 읽어서 X-CSRF-Token 헤더로 echo
    response.set_cookie(
        key=CSRF_TOKEN_COOKIE,
        value=csrf_token,
        max_age=exp_seconds,
        httponly=False,
        secure=secure_cookies,
        samesite=samesite,
        path="/",
    )
    return csrf_token


class LoginTokenResponse(TokenResponse):
    csrf_token: Optional[str] = None


@router.post("/login", response_model=LoginTokenResponse)
def login(
    req: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> LoginTokenResponse:
    user = db.execute(select(User).where(User.email == req.email)).scalar_one_or_none()
    if user is None or user.disabled or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="invalid credentials")
    token, exp = issue_token(user)
    audit_record(
        db,
        event_type="user_login",
        actor=f"user:{user.id}",
        subject_ref=f"user:{user.id}",
        payload={"role": user.role},
    )
    # 쿠키 + body 모두 발급 (legacy 호환). SPA는 cookie 사용 권장.
    delta_sec = int((exp - datetime.utcnow().replace(tzinfo=exp.tzinfo)).total_seconds())
    csrf = _set_auth_cookies(response, token, max(60, delta_sec))
    return LoginTokenResponse(
        access_token=token,
        expires_at=exp.isoformat(),
        user=_to_out(user),
        csrf_token=csrf,
    )


@router.post("/logout")
def logout(response: Response, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    response.delete_cookie(ACCESS_TOKEN_COOKIE, path="/")
    response.delete_cookie(CSRF_TOKEN_COOKIE, path="/")
    audit_record(
        db,
        event_type="user_logout",
        actor=f"user:{user.id}",
        subject_ref=f"user:{user.id}",
        payload={},
    )
    return {"ok": True}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)) -> UserOut:
    return _to_out(user)


class BootstrapAdminRequest(BaseModel):
    """초기 부트스트랩 — admin 사용자가 1명도 없을 때만 허용."""
    email: EmailStr
    password: str = Field(..., min_length=8)


@router.post("/bootstrap_admin", response_model=UserOut)
def bootstrap_admin(req: BootstrapAdminRequest, db: Session = Depends(get_db)) -> UserOut:
    has_admin = db.execute(
        select(User).where(User.role == UserRole.ADMIN.value).limit(1)
    ).scalar_one_or_none()
    if has_admin is not None:
        raise HTTPException(status_code=403, detail="admin already exists; use /auth/register")
    user = User(
        email=req.email,
        password_hash=hash_password(req.password),
        role=UserRole.ADMIN.value,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    audit_record(
        db,
        event_type="admin_bootstrapped",
        actor="system",
        subject_ref=f"user:{user.id}",
        payload={"email": user.email},
    )
    return _to_out(user)
