"""Activity recommendation 테스트."""

from datetime import datetime, timedelta, timezone

from app.models.checkin import CheckIn
from app.services.recommendation_service import recommend_activities


def _insert_checkin(db, sid, **kwargs):
    defaults = dict(
        happiness=5, sadness=2, anger=0, stress=3, worry=2, academic_anxiety=2,
    )
    defaults.update(kwargs)
    ci = CheckIn(student_id_hashed=sid, **defaults)
    db.add(ci)
    db.commit()
    return ci


# ── default (no history) ─────────────────────────────────────
def test_recommend_default_for_no_history(client) -> None:
    from app.db import SessionLocal
    with SessionLocal() as db:
        recs = recommend_activities(db, student_id_hashed="stu_none", top_k=3)
    assert len(recs) == 3
    codes = [r.activity.code for r in recs]
    assert "box_breathing_4" in codes


# ── stress 높음 → calm_now ───────────────────────────────────
def test_high_stress_recommends_calm_now(client) -> None:
    from app.db import SessionLocal
    sid = "stu_stress"
    with SessionLocal() as db:
        _insert_checkin(db, sid, stress=9, worry=8)
        recs = recommend_activities(db, student_id_hashed=sid, top_k=5)
    tracks = {r.activity.track.value for r in recs}
    assert "calm_now" in tracks


# ── academic anxiety 높음 → test_anxiety 트랙 ────────────────
def test_high_academic_anxiety_recommends_test_anxiety(client) -> None:
    from app.db import SessionLocal
    sid = "stu_test"
    with SessionLocal() as db:
        _insert_checkin(db, sid, academic_anxiety=9, stress=5)
        recs = recommend_activities(db, student_id_hashed=sid, top_k=3)
    tracks = {r.activity.track.value for r in recs}
    assert "test_anxiety" in tracks
    # boost 가 더 강함 (1.5배) — 첫 추천
    assert recs[0].activity.track.value == "test_anxiety"


# ── 낮은 happiness → CBT/행동활성화 ──────────────────────────
def test_low_happiness_recommends_behavioral_activation(client) -> None:
    from app.db import SessionLocal
    sid = "stu_lowhap"
    with SessionLocal() as db:
        _insert_checkin(db, sid, happiness=1, sadness=8)
        recs = recommend_activities(db, student_id_hashed=sid, top_k=5)
    codes = [r.activity.code for r in recs]
    assert any(c.startswith("cbt") for c in codes) or "behavioral_activation" in " ".join(
        [t for r in recs for t in r.activity.tags]
    )


# ── 분노 → 그라운딩/self_soothing ────────────────────────────
def test_high_anger_recommends_grounding(client) -> None:
    from app.db import SessionLocal
    sid = "stu_anger"
    with SessionLocal() as db:
        _insert_checkin(db, sid, anger=9, happiness=3)
        recs = recommend_activities(db, student_id_hashed=sid, top_k=5)
    titles = " ".join(r.activity.title for r in recs)
    tags = " ".join([t for r in recs for t in r.activity.tags])
    assert "그라운딩" in titles or "grounding" in tags or "self_soothing" in tags


# ── chronic stress boost ─────────────────────────────────────
def test_chronic_stress_boosts_mindfulness(client) -> None:
    from app.db import SessionLocal
    sid = "stu_chronic"
    today = datetime.now(timezone.utc).date()
    with SessionLocal() as db:
        for offset in range(7):
            day = today - timedelta(days=offset)
            ts = datetime.combine(day, datetime.min.time()).replace(tzinfo=timezone.utc)
            db.add(CheckIn(
                student_id_hashed=sid, timestamp=ts,
                happiness=2, sadness=7, anger=3, stress=8, worry=8, academic_anxiety=5,
            ))
        db.commit()
        recs = recommend_activities(db, student_id_hashed=sid, top_k=5)
    tracks = [r.activity.track.value for r in recs]
    assert "mindfulness" in tracks


# ── reasons 필드 비어있지 않음 ───────────────────────────────
def test_recommendations_include_reasons(client) -> None:
    from app.db import SessionLocal
    sid = "stu_reasons"
    with SessionLocal() as db:
        _insert_checkin(db, sid, stress=8, worry=7)
        recs = recommend_activities(db, student_id_hashed=sid, top_k=3)
    assert all(r.reasons for r in recs), "추천 사유가 포함되어야 함"


# ── API ───────────────────────────────────────────────────────
def test_api_recommend_returns_list(client) -> None:
    r = client.get("/activities/recommend/stu_api")
    assert r.status_code == 200
    body = r.json()
    assert isinstance(body, list)
    assert all("code" in a for a in body)
    assert all("score" in a for a in body)
    assert all("reasons" in a for a in body)


def test_api_recommend_respects_top_k(client) -> None:
    r = client.get("/activities/recommend/stu_api?top_k=1")
    assert r.status_code == 200
    assert len(r.json()) == 1
