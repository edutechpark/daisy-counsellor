"""Auth 서비스 — 비밀번호 해시, JWT 발급/검증, 익명 식별자 파생.

설계:
- Password: bcrypt (passlib 대신 bcrypt 직접 사용해 deps 최소화).
- JWT: HS256, env에서 시크릿. 토큰 payload = {sub, role, sid (학생용 student_id_hashed), exp}.
- student_id_hashed는 사용자 이메일에서 결정론적으로 파생 (SHA-256). 학교 외부에선 역추적 불가.
"""

import hashlib
import os
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple

import bcrypt
import jwt

from app.models.user import User, UserRole


_JWT_SECRET = os.environ.get("COUNSELLOR_JWT_SECRET", "dev-secret-change-in-prod")
_JWT_ALG = "HS256"
_JWT_TTL_HOURS = int(os.environ.get("COUNSELLOR_JWT_TTL_HOURS", "8"))


def hash_password(password: str) -> str:
    if not password or len(password) < 8:
        raise ValueError("password must be at least 8 chars")
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def derive_student_id_hashed(email: str, salt: Optional[str] = None) -> str:
    """이메일 → 결정론적 익명 식별자 (학생용)."""
    salt = salt or os.environ.get("COUNSELLOR_STUDENT_ID_SALT", "counsellor-static-salt")
    h = hashlib.sha256(f"{salt}:{email.lower().strip()}".encode("utf-8")).hexdigest()
    return f"stu_{h[:32]}"


def issue_token(user: User) -> Tuple[str, datetime]:
    now = datetime.now(timezone.utc)
    exp = now + timedelta(hours=_JWT_TTL_HOURS)
    payload = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role,
        "sid": user.student_id_hashed,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    return jwt.encode(payload, _JWT_SECRET, algorithm=_JWT_ALG), exp


def decode_token(token: str) -> dict:
    return jwt.decode(token, _JWT_SECRET, algorithms=[_JWT_ALG])
