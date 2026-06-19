"""Anonymization 서비스 + admin trigger 테스트."""

from datetime import datetime, timedelta, timezone

from app.models.checkin import CheckIn
from app.services.anonymization_service import (
    ANONYMIZE_AFTER_HOURS,
    anonymize_checkin_free_text,
)


def test_recent_checkin_not_anonymized(client) -> None:
    from app.db import SessionLocal
    with SessionLocal() as db:
        ci = CheckIn(
            student_id_hashed="stu_recent",
            timestamp=datetime.now(timezone.utc) - timedelta(hours=1),
            happiness=5, sadness=5, anger=0, stress=5, worry=5, academic_anxiety=5,
            free_text="오늘 학교가 평범했어",
        )
        db.add(ci)
        db.commit()

        n = anonymize_checkin_free_text(db)
        assert n == 0
        db.refresh(ci)
        assert ci.free_text == "오늘 학교가 평범했어"
        assert ci.anonymized_at is None


def test_old_checkin_anonymized_with_tag_preserved(client) -> None:
    from app.db import SessionLocal
    with SessionLocal() as db:
        ci = CheckIn(
            student_id_hashed="stu_old",
            timestamp=datetime.now(timezone.utc) - timedelta(hours=ANONYMIZE_AFTER_HOURS + 1),
            happiness=1, sadness=9, anger=0, stress=9, worry=9, academic_anxiety=8,
            free_text="죽고 싶다는 생각이 들어",
            derived_tags_json='["suicide_ideation"]',
        )
        db.add(ci)
        db.commit()
        n = anonymize_checkin_free_text(db)
        assert n == 1
        db.refresh(ci)
        assert "[REDACTED" in ci.free_text
        assert "suicide_ideation" in ci.free_text
        assert ci.anonymized_at is not None


def test_anonymization_idempotent(client) -> None:
    from app.db import SessionLocal
    with SessionLocal() as db:
        ci = CheckIn(
            student_id_hashed="stu_idem",
            timestamp=datetime.now(timezone.utc) - timedelta(hours=ANONYMIZE_AFTER_HOURS + 5),
            happiness=5, sadness=5, anger=0, stress=5, worry=5, academic_anxiety=5,
            free_text="평범한 글",
        )
        db.add(ci)
        db.commit()
        n1 = anonymize_checkin_free_text(db)
        n2 = anonymize_checkin_free_text(db)
        assert n1 == 1
        assert n2 == 0  # 이미 처리됨


def test_admin_endpoint_audit_record_created(client) -> None:
    # bootstrap admin + login + run
    client.post("/auth/bootstrap_admin", json={"email": "ad@s.kr", "password": "verysecret1"})
    tok = client.post("/auth/login", json={"email": "ad@s.kr", "password": "verysecret1"}).json()["access_token"]
    r = client.post("/admin/anonymize/run", headers={"Authorization": f"Bearer {tok}"})
    assert r.status_code == 200

    log = client.get("/audit/events", params={"event_type": "anonymization_run"}).json()
    assert log, "anonymization_run audit event expected"
    assert log[0]["actor"].startswith("admin:")
