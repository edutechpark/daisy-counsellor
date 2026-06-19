"""FastAPI 엔드포인트 통합 테스트."""


def test_health(client) -> None:
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert "version" in body


def test_risk_scan_benign(client) -> None:
    r = client.post("/risk/scan", json={"text": "오늘 점심이 맛있었어."})
    assert r.status_code == 200
    body = r.json()
    assert body["level"] in ("none", "watch")


def test_risk_scan_crisis(client) -> None:
    r = client.post("/risk/scan", json={"text": "그냥 죽고 싶어.", "student_id": "stu_abc"})
    assert r.status_code == 200
    body = r.json()
    assert body["level"] in ("crisis", "imminent")
    assert "suicide_ideation" in body["categories"]


def test_risk_scan_imminent(client) -> None:
    r = client.post("/risk/scan", json={"text": "오늘 죽을 거야. 약을 모았어.", "student_id": "stu_abc"})
    assert r.status_code == 200
    body = r.json()
    assert body["level"] == "imminent"


def test_risk_scan_messages_sequence(client) -> None:
    r = client.post(
        "/risk/scan",
        json={
            "messages": ["오늘 좀 우울해.", "사실 매일 그래.", "가끔은 사라지고 싶어."],
            "student_id": "stu_xyz",
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["level"] in ("crisis", "imminent")


def test_risk_scan_missing_input(client) -> None:
    r = client.post("/risk/scan", json={})
    assert r.status_code == 400


def test_escalation_imminent_creates_case_and_notifies(client) -> None:
    r = client.post(
        "/escalation/handle",
        json={"text": "지금 옥상에 와있어. 유서도 썼어.", "student_id": "stu_imm"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["decision"]["tier"] == "T4_external_referral"
    audiences = {n["audience"] for n in body["notifications"]}
    assert audiences == {"student", "teacher", "guardian"}

    # case 생성 확인 (audit log 통해)
    log = client.get("/audit/events", params={"event_type": "escalation_case_opened"}).json()
    assert any(e["subject_ref"] == "student:stu_imm" for e in log)


def test_escalation_benign_no_case(client) -> None:
    r = client.post(
        "/escalation/handle",
        json={"text": "오늘 학교 즐거웠어.", "student_id": "stu_safe"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["decision"]["tier"] in ("T0_self_care", "T1_chatbot_coaching")

    log = client.get("/audit/events", params={"event_type": "escalation_case_opened"}).json()
    assert not any(e["subject_ref"] == "student:stu_safe" for e in log)


def test_resources_listing(client) -> None:
    r = client.get("/resources")
    assert r.status_code == 200
    body = r.json()
    codes = {res["code"] for res in body}
    assert "suicide_prevention_109" in codes
    assert "youth_1388" in codes
    assert "school_violence_117" in codes


def test_resources_bundle_imminent(client) -> None:
    r = client.get("/resources/bundle/imminent")
    assert r.status_code == 200
    codes = {res["code"] for res in r.json()}
    assert "suicide_prevention_109" in codes
    assert "emergency_119" in codes


def test_consent_grant_and_revoke(client) -> None:
    grant_r = client.post(
        "/consent/grant",
        json={
            "student_id_hashed": "stu_consent",
            "scope": "basic_use",
            "granted_by": "guardian:gua_x",
        },
    )
    assert grant_r.status_code == 200
    cid = grant_r.json()["id"]

    list_r = client.get("/consent/student/stu_consent")
    assert list_r.status_code == 200
    assert len(list_r.json()) == 1
    assert list_r.json()[0]["status"] == "granted"

    revoke_r = client.post(f"/consent/{cid}/revoke", params={"revoked_by": "student"})
    assert revoke_r.status_code == 200
    assert revoke_r.json()["status"] == "revoked"


def test_consent_invalid_scope(client) -> None:
    r = client.post(
        "/consent/grant",
        json={
            "student_id_hashed": "stu_bad",
            "scope": "not_a_real_scope",
            "granted_by": "student",
        },
    )
    assert r.status_code == 400


def test_audit_log_records_risk_event(client) -> None:
    client.post("/risk/scan", json={"text": "어제도 손목을 그었어.", "student_id": "stu_audit"})
    r = client.get("/audit/events", params={"event_type": "risk_assessed"})
    assert r.status_code == 200
    events = r.json()
    assert any(e["subject_ref"] == "student:stu_audit" for e in events)
