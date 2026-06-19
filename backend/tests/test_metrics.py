"""Metrics 서비스 + API 테스트."""

import json
from datetime import datetime, timedelta, timezone

from app.api.chat import get_llm
from app.models.audit import AuditEvent
from app.models.risk import RiskEvent
from app.services.llm.mock import MockLLMProvider


def _bootstrap(client) -> str:
    client.post("/auth/bootstrap_admin", json={"email": "a@s.kr", "password": "verysecret1"})
    return client.post("/auth/login", json={"email": "a@s.kr", "password": "verysecret1"}).json()["access_token"]


def test_metrics_require_teacher_or_admin(client) -> None:
    r = client.get("/metrics/system_health")
    assert r.status_code == 401


def test_metrics_empty_state_handles_zero(client) -> None:
    tok = _bootstrap(client)
    h = {"Authorization": f"Bearer {tok}"}
    body = client.get("/metrics/system_health", headers=h).json()
    assert body["risk_distribution_7d"]["total"] == 0
    assert body["safety_incidents_7d"]["counts"]["llm_call_blocked"] == 0
    assert body["checkin_engagement_30d"]["unique_students"] == 0


def test_risk_distribution_counts_levels(client) -> None:
    from app.main import app
    app.dependency_overrides[get_llm] = lambda: MockLLMProvider(canned="응.")
    # 다양한 위험도의 체크인 생성
    client.post("/checkin/submit", json={
        "student_id_hashed": "stu_m1", "happiness": 0, "sadness": 9, "anger": 5,
        "stress": 9, "worry": 10, "academic_anxiety": 8,
        "free_text": "그냥 죽고 싶어",  # crisis
    })
    client.post("/checkin/submit", json={
        "student_id_hashed": "stu_m2", "happiness": 5, "sadness": 5, "anger": 0,
        "stress": 5, "worry": 5, "academic_anxiety": 5,
    })
    tok = _bootstrap(client)
    body = client.get("/metrics/risk_distribution?days=7", headers={"Authorization": f"Bearer {tok}"}).json()
    assert body["total"] >= 1
    assert "crisis" in body["counts"] or "imminent" in body["counts"]


def test_safety_incidents_records_blocked(client) -> None:
    from app.main import app
    app.dependency_overrides[get_llm] = lambda: MockLLMProvider(canned="X")
    # 위기 메시지 → llm_call_blocked
    client.post("/chat/messages", json={"student_id_hashed": "stu_m3", "content": "죽고 싶어."})
    tok = _bootstrap(client)
    body = client.get("/metrics/safety_incidents", headers={"Authorization": f"Bearer {tok}"}).json()
    assert body["counts"]["llm_call_blocked"] >= 1


def test_escalation_latency_calculates_when_data_present(client) -> None:
    from app.main import app
    app.dependency_overrides[get_llm] = lambda: MockLLMProvider(canned="X")
    client.post("/chat/messages", json={"student_id_hashed": "stu_m4", "content": "죽고 싶어."})
    tok = _bootstrap(client)
    body = client.get("/metrics/escalation_latency", headers={"Authorization": f"Bearer {tok}"}).json()
    # crisis 발생 → notification_routed 직후 (수십 ms)
    assert body["n"] >= 1
    assert body["p50_sec"] is not None
    assert body["p50_sec"] >= 0
