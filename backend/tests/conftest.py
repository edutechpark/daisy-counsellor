"""테스트 공용 fixtures — 임시 in-memory SQLite로 DB 격리."""

import os
import tempfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# DATABASE_URL을 테스트용으로 오버라이드 (app.config 임포트 전)
_tmp_dir = tempfile.mkdtemp(prefix="counsellor_test_")
os.environ["COUNSELLOR_TEST_DB"] = os.path.join(_tmp_dir, "test.db")
# TestClient는 http://testserver 사용 → secure cookie는 전송되지 않음.
# 프로덕션 default(1)는 유지하되 테스트에선 끔.
os.environ.setdefault("COUNSELLOR_COOKIE_SECURE", "0")


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    db_url = f"sqlite:///{db_path}"

    # app.db 모듈을 재초기화하여 테스트 DB 사용
    from app import db as app_db

    test_engine = create_engine(db_url, connect_args={"check_same_thread": False})
    test_session = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

    monkeypatch.setattr(app_db, "engine", test_engine)
    monkeypatch.setattr(app_db, "SessionLocal", test_session)

    # 모델 임포트하여 메타데이터 등록 후 create_all
    from app.models import (  # noqa: F401
        activity, audit, checkin, consent, conversation, document,
        escalation, risk, session_summary, user,
    )
    app_db.Base.metadata.create_all(bind=test_engine)

    # main 임포트는 monkeypatch 이후 (lifespan이 init_db 호출하므로 또 create_all됨 — idempotent)
    from app.main import app

    # get_db 의존성 오버라이드
    def override_get_db():
        s = test_session()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[app_db.get_db] = override_get_db

    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()
