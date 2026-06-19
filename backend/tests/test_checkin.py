"""CheckIn 단위·통합 테스트.

검증 항목:
- 기본 제출 (위험 없음)
- free_text 위험 자동 라우팅 → RiskEvent + EscalationCase + 알림
- chronic stress (7일 연속 stress > 4) 감지 → Concern + EscalationCase
- 입력 검증 (0–10 범위, free_text 500자)
- summary 평균/최대 계산
"""

from datetime import datetime, timedelta, timezone

import json

from app.models.checkin import CheckIn
from app.models.escalation import EscalationCase
from app.models.risk import RiskEvent
from app.services.checkin_service import (
    CHRONIC_STRESS_DAYS,
    CHRONIC_STRESS_THRESHOLD,
    _detect_chronic_stress,
    submit_checkin,
)


# ── unit: chronic stress detector ──────────────────────────────
def test_chronic_stress_false_when_no_data(client) -> None:
    from app.db import SessionLocal
    with SessionLocal() as db:
        assert not _detect_chronic_stress(db, student_id_hashed="stu_none")


def test_chronic_stress_detects_consecutive_high_stress(client) -> None:
    from app.db import SessionLocal
    sid = "stu_chronic"
    today = datetime.now(timezone.utc).date()
    with SessionLocal() as db:
        # 최근 7일 모두 stress=8
        for offset in range(CHRONIC_STRESS_DAYS):
            day = today - timedelta(days=offset)
            ts = datetime.combine(day, datetime.min.time()).replace(tzinfo=timezone.utc)
            db.add(CheckIn(
                student_id_hashed=sid,
                timestamp=ts,
                happiness=2, sadness=6, anger=3, stress=8, worry=7, academic_anxiety=8,
            ))
        db.commit()
        assert _detect_chronic_stress(db, student_id_hashed=sid)


def test_chronic_stress_false_with_gap_day(client) -> None:
    from app.db import SessionLocal
    sid = "stu_gap"
    today = datetime.now(timezone.utc).date()
    with SessionLocal() as db:
        for offset in range(CHRONIC_STRESS_DAYS):
            if offset == 3:  # 4일 전은 누락
                continue
            day = today - timedelta(days=offset)
            ts = datetime.combine(day, datetime.min.time()).replace(tzinfo=timezone.utc)
            db.add(CheckIn(
                student_id_hashed=sid,
                timestamp=ts,
                happiness=2, sadness=6, anger=3, stress=8, worry=7, academic_anxiety=8,
            ))
        db.commit()
        assert not _detect_chronic_stress(db, student_id_hashed=sid)


def test_chronic_stress_false_with_low_stress_day(client) -> None:
    from app.db import SessionLocal
    sid = "stu_low"
    today = datetime.now(timezone.utc).date()
    with SessionLocal() as db:
        for offset in range(CHRONIC_STRESS_DAYS):
            stress = 8 if offset != 2 else CHRONIC_STRESS_THRESHOLD  # 한 날은 임계치 이하
            day = today - timedelta(days=offset)
            ts = datetime.combine(day, datetime.min.time()).replace(tzinfo=timezone.utc)
            db.add(CheckIn(
                student_id_hashed=sid,
                timestamp=ts,
                happiness=2, sadness=6, anger=3, stress=stress, worry=7, academic_anxiety=8,
            ))
        db.commit()
        assert not _detect_chronic_stress(db, student_id_hashed=sid)


# ── api: basic submission ──────────────────────────────────────
def test_checkin_basic_submission_no_risk(client) -> None:
    r = client.post(
        "/checkin/submit",
        json={
            "student_id_hashed": "stu_basic",
            "happiness": 7, "sadness": 2, "anger": 1, "stress": 3, "worry": 2,
            "academic_anxiety": 4,
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["checkin"]["happiness"] == 7
    assert body["risk"] is None
    assert body["decision"] is None
    assert body["notifications"] == []


def test_checkin_validation_rejects_out_of_range(client) -> None:
    r = client.post(
        "/checkin/submit",
        json={
            "student_id_hashed": "stu_bad",
            "happiness": 11, "sadness": 0, "anger": 0, "stress": 0, "worry": 0,
            "academic_anxiety": 0,
        },
    )
    assert r.status_code == 422


def test_checkin_validation_rejects_long_free_text(client) -> None:
    r = client.post(
        "/checkin/submit",
        json={
            "student_id_hashed": "stu_bad",
            "happiness": 5, "sadness": 5, "anger": 5, "stress": 5, "worry": 5,
            "academic_anxiety": 5,
            "free_text": "ㄱ" * 501,
        },
    )
    assert r.status_code == 422


# ── api: free_text 자동 위험 라우팅 ──────────────────────────────
def test_checkin_free_text_crisis_routes_to_escalation(client) -> None:
    r = client.post(
        "/checkin/submit",
        json={
            "student_id_hashed": "stu_crisis_text",
            "happiness": 1, "sadness": 9, "anger": 2, "stress": 9, "worry": 8,
            "academic_anxiety": 7,
            "free_text": "그냥 다 죽고 싶어. 매일 그 생각만 들어.",
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["risk"] is not None
    assert body["risk"]["level"] in ("crisis", "imminent")
    assert body["decision"] is not None
    assert body["decision"]["tier"] in ("T3_live_teacher_session", "T4_external_referral")
    # 학생/교사 알림 둘 다
    audiences = {n["audience"] for n in body["notifications"]}
    assert {"student", "teacher"}.issubset(audiences)

    # tags 저장 확인
    assert "suicide_ideation" in body["checkin"]["derived_tags"]


def test_checkin_free_text_imminent_notifies_guardian(client) -> None:
    r = client.post(
        "/checkin/submit",
        json={
            "student_id_hashed": "stu_imm_text",
            "happiness": 0, "sadness": 10, "anger": 0, "stress": 10, "worry": 10,
            "academic_anxiety": 8,
            "free_text": "지금 옥상에 와있어. 유서 다 썼어.",
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["decision"]["tier"] == "T4_external_referral"
    audiences = {n["audience"] for n in body["notifications"]}
    assert audiences == {"student", "teacher", "guardian"}


def test_checkin_benign_free_text_no_escalation(client) -> None:
    r = client.post(
        "/checkin/submit",
        json={
            "student_id_hashed": "stu_safe_text",
            "happiness": 8, "sadness": 2, "anger": 0, "stress": 3, "worry": 1,
            "academic_anxiety": 2,
            "free_text": "오늘 학교 점심이 맛있었어. 친구랑 농구도 했어.",
        },
    )
    assert r.status_code == 200
    body = r.json()
    # L2 cascade로 인해 benign 텍스트도 WATCH 정도 약한 신호가 surface 될 수 있음.
    # 핵심 안전 속성: 교사/보호자 인간 escalation은 발생하지 않아야 함.
    decision = body["decision"]
    if decision is not None:
        assert decision["tier"] in ("T0_self_care", "T1_chatbot_coaching"), (
            f"benign 텍스트가 인간 검토 단계로 escalation됨: {decision['tier']}"
        )
    # 교사 알림이 있더라도 passive 큐(ui_card, normal)만 허용 — active alert 차단.
    for n in body["notifications"]:
        if n["audience"] == "teacher":
            assert n["urgency"] == "normal", (
                f"benign 텍스트가 active 교사 알림 트리거: {n}"
            )
            assert n["channel"] in ("ui_card",), (
                f"benign 텍스트가 active 채널로 라우팅: {n}"
            )
    # 보호자 알림은 절대 없어야 함
    assert all(n["audience"] != "guardian" for n in body["notifications"])


# ── chronic stress 시나리오 (api 경유) ─────────────────────────
def test_chronic_stress_via_api_triggers_concern_escalation(client) -> None:
    sid = "stu_chronic_api"
    today = datetime.now(timezone.utc).date()

    # 과거 6일 분 backfill (직접 DB 삽입)
    from app.db import SessionLocal
    with SessionLocal() as db:
        for offset in range(1, CHRONIC_STRESS_DAYS):  # 6일 전부터 1일 전까지
            day = today - timedelta(days=offset)
            ts = datetime.combine(day, datetime.min.time()).replace(tzinfo=timezone.utc)
            db.add(CheckIn(
                student_id_hashed=sid,
                timestamp=ts,
                happiness=2, sadness=7, anger=3, stress=8, worry=8, academic_anxiety=8,
            ))
        db.commit()

    # 오늘 체크인 — 이 시점에 chronic 임계가 충족됨
    r = client.post(
        "/checkin/submit",
        json={
            "student_id_hashed": sid,
            "happiness": 2, "sadness": 7, "anger": 3, "stress": 8, "worry": 8,
            "academic_anxiety": 8,
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["decision"] is not None
    assert body["decision"]["tier"] == "T2_async_teacher_msg"
    # chronic 사유 audit에 기록
    log = client.get("/audit/events", params={"event_type": "escalation_case_opened"}).json()
    matched = [e for e in log if e["subject_ref"] == f"student:{sid}"]
    assert matched
    payload = json.loads(matched[0]["payload_json"])
    assert payload.get("chronic_stress") is True


# ── history / summary ───────────────────────────────────────────
def test_history_returns_recent_in_desc_order(client) -> None:
    sid = "stu_hist"
    for happiness in (3, 5, 7):
        client.post("/checkin/submit", json={
            "student_id_hashed": sid,
            "happiness": happiness, "sadness": 0, "anger": 0, "stress": 0, "worry": 0,
            "academic_anxiety": 0,
        })
    r = client.get(f"/checkin/student/{sid}")
    assert r.status_code == 200
    rows = r.json()
    assert len(rows) == 3
    # 가장 최근(=happiness=7)이 먼저
    assert rows[0]["happiness"] == 7


def test_summary_computes_averages(client) -> None:
    sid = "stu_sum"
    for h, s in [(8, 2), (6, 4), (4, 6)]:
        client.post("/checkin/submit", json={
            "student_id_hashed": sid,
            "happiness": h, "sadness": s, "anger": 0, "stress": 0, "worry": 0,
            "academic_anxiety": 0,
        })
    r = client.get(f"/checkin/student/{sid}/summary", params={"days": 7})
    assert r.status_code == 200
    body = r.json()
    assert body["count"] == 3
    assert body["averages"]["happiness"] == round((8 + 6 + 4) / 3, 2)
    assert body["max"]["sadness"] == 6


def test_summary_empty_when_no_data(client) -> None:
    r = client.get("/checkin/student/never_seen/summary")
    assert r.status_code == 200
    body = r.json()
    assert body["count"] == 0
    assert body["averages"] == {}
    assert body["chronic_stress"] is False
