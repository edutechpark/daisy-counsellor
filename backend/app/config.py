"""환경별 설정 — env 변수로 외부화 (로컬/Render/NCP 모두 호환).

핵심 env:
  COUNSELLOR_DB_URL          PostgreSQL 사용 시 postgresql://... 로 override
  COUNSELLOR_CORS_ORIGINS    크로스도메인 프론트 URL (comma 구분)
  COUNSELLOR_COOKIE_SAMESITE lax (default) | none (크로스도메인) | strict
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# DB — env 우선, 없으면 로컬 SQLite
# Render PostgreSQL은 자동으로 DATABASE_URL을 주입함 (그것도 fallback으로 수용)
DATABASE_URL = (
    os.environ.get("COUNSELLOR_DB_URL")
    or os.environ.get("DATABASE_URL")
    or f"sqlite:///{DATA_DIR / 'counsellor.db'}"
)

# Render postgres://가 SQLAlchemy 2에선 postgresql:// 로 정규화 필요
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = "postgresql://" + DATABASE_URL[len("postgres://"):]

# CORS — 프론트엔드 도메인 화이트리스트
_cors_raw = os.environ.get("COUNSELLOR_CORS_ORIGINS", "")
CORS_ORIGINS = [o.strip() for o in _cors_raw.split(",") if o.strip()]

APP_NAME = "counsellor"
APP_VERSION = "0.0.1-phase3"
