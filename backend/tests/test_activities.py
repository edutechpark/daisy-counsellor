"""Activity library + 완료 기록 테스트."""


def test_list_activities(client) -> None:
    r = client.get("/activities")
    assert r.status_code == 200
    items = r.json()
    codes = {a["code"] for a in items}
    assert "box_breathing_4" in codes
    assert "grounding_5_4_3_2_1" in codes
    assert "cbt_thought_record" in codes
    assert "mindful_breath_10" in codes


def test_list_activities_filter_by_track(client) -> None:
    r = client.get("/activities", params={"track": "calm_now"})
    assert r.status_code == 200
    items = r.json()
    assert items
    assert all(a["track"] == "calm_now" for a in items)


def test_get_activity_returns_steps(client) -> None:
    r = client.get("/activities/box_breathing_4")
    assert r.status_code == 200
    body = r.json()
    assert body["code"] == "box_breathing_4"
    assert len(body["steps"]) > 0
    assert all("seconds" in s and "text" in s for s in body["steps"])


def test_unknown_activity_404(client) -> None:
    r = client.get("/activities/never_exists")
    assert r.status_code == 404


def test_complete_activity_with_suds(client) -> None:
    r = client.post(
        "/activities/box_breathing_4/complete",
        json={
            "student_id_hashed": "stu_act",
            "duration_sec": 240,
            "pre_suds": 8,
            "post_suds": 4,
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["activity_code"] == "box_breathing_4"
    assert body["pre_suds"] == 8
    assert body["post_suds"] == 4
    assert body["suds_delta"] == -4


def test_complete_unknown_activity_404(client) -> None:
    r = client.post(
        "/activities/never_exists/complete",
        json={"student_id_hashed": "stu_x"},
    )
    assert r.status_code == 404


def test_completions_history(client) -> None:
    sid = "stu_hist_act"
    for code in ("box_breathing_4", "grounding_5_4_3_2_1", "box_breathing_4"):
        client.post(f"/activities/{code}/complete", json={"student_id_hashed": sid})

    r = client.get(f"/activities/student/{sid}/completions")
    assert r.status_code == 200
    items = r.json()
    assert len(items) == 3
    # 최근 정렬 (desc)
    times = [a["completed_at"] for a in items]
    assert times == sorted(times, reverse=True)


def test_complete_validation_suds_out_of_range(client) -> None:
    r = client.post(
        "/activities/box_breathing_4/complete",
        json={"student_id_hashed": "stu_bad", "pre_suds": 15},
    )
    assert r.status_code == 422
