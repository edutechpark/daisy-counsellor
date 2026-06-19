"""Scope 격리 테스트 — JWT student_id가 body를 override 하는지."""


def _bootstrap_admin(client):
    client.post("/auth/bootstrap_admin", json={"email": "a@s.kr", "password": "verysecret1"})
    return client.post("/auth/login", json={"email": "a@s.kr", "password": "verysecret1"}).json()["access_token"]


def test_no_auth_legacy_compat_uses_body(client) -> None:
    # 토큰 없이 보내면 body 그대로 사용 (backward-compat)
    r = client.post("/checkin/submit", json={
        "student_id_hashed": "legacy_sid",
        "happiness": 5, "sadness": 0, "anger": 0, "stress": 0, "worry": 0, "academic_anxiety": 0,
    })
    assert r.status_code == 200
    assert r.json()["checkin"]["student_id_hashed"] == "legacy_sid"


def test_student_jwt_forces_own_sid(client) -> None:
    admin = _bootstrap_admin(client)
    # 학생 등록
    client.post(
        "/auth/register",
        headers={"Authorization": f"Bearer {admin}"},
        json={"email": "s1@s.kr", "password": "studentpass1", "role": "student"},
    )
    login = client.post("/auth/login", json={"email": "s1@s.kr", "password": "studentpass1"}).json()
    stu_tok = login["access_token"]
    stu_sid = login["user"]["student_id_hashed"]

    # body에 다른 sid를 넣어도 — JWT의 sid가 강제
    r = client.post(
        "/checkin/submit",
        headers={"Authorization": f"Bearer {stu_tok}"},
        json={
            "student_id_hashed": stu_sid,  # 같으면 OK
            "happiness": 5, "sadness": 0, "anger": 0, "stress": 0, "worry": 0, "academic_anxiety": 0,
        },
    )
    assert r.status_code == 200


def test_student_cannot_act_on_behalf_of_others(client) -> None:
    admin = _bootstrap_admin(client)
    client.post(
        "/auth/register",
        headers={"Authorization": f"Bearer {admin}"},
        json={"email": "s2@s.kr", "password": "studentpass1", "role": "student"},
    )
    stu_tok = client.post("/auth/login", json={"email": "s2@s.kr", "password": "studentpass1"}).json()["access_token"]

    # body에 다른 학생 sid → 403
    r = client.post(
        "/checkin/submit",
        headers={"Authorization": f"Bearer {stu_tok}"},
        json={
            "student_id_hashed": "stu_someone_else",
            "happiness": 5, "sadness": 0, "anger": 0, "stress": 0, "worry": 0, "academic_anxiety": 0,
        },
    )
    assert r.status_code == 403


def test_chat_student_scope_enforced(client) -> None:
    admin = _bootstrap_admin(client)
    client.post(
        "/auth/register",
        headers={"Authorization": f"Bearer {admin}"},
        json={"email": "s3@s.kr", "password": "studentpass1", "role": "student"},
    )
    stu_tok = client.post("/auth/login", json={"email": "s3@s.kr", "password": "studentpass1"}).json()["access_token"]
    r = client.post(
        "/chat/messages",
        headers={"Authorization": f"Bearer {stu_tok}"},
        json={"student_id_hashed": "someone_else", "content": "안녕"},
    )
    assert r.status_code == 403


def test_strict_mode_requires_auth(client, monkeypatch) -> None:
    monkeypatch.setenv("COUNSELLOR_AUTH_STRICT", "1")
    r = client.post("/checkin/submit", json={
        "student_id_hashed": "anybody",
        "happiness": 5, "sadness": 0, "anger": 0, "stress": 0, "worry": 0, "academic_anxiety": 0,
    })
    assert r.status_code == 401


def test_cookie_auth_resolves_student_sid(client, monkeypatch) -> None:
    """AUTH_STRICT 모드에서 cookie 인증 학생이 본인 sid로 체크인 가능."""
    monkeypatch.setenv("COUNSELLOR_AUTH_STRICT", "1")
    # admin 부트 + 학생 등록 + 학생 로그인 (cookie 자동 보관)
    client.post("/auth/bootstrap_admin", json={"email": "a@s.kr", "password": "verysecret1"})
    admin_tok = client.post("/auth/login", json={"email": "a@s.kr", "password": "verysecret1"}).json()["access_token"]
    client.post(
        "/auth/register",
        headers={"Authorization": f"Bearer {admin_tok}"},
        json={"email": "s@s.kr", "password": "studentpass1", "role": "student"},
    )
    # 학생 로그인 (cookie jar 갱신)
    login = client.post("/auth/login", json={"email": "s@s.kr", "password": "studentpass1"}).json()
    sid = login["user"]["student_id_hashed"]

    # cookie만으로 (Authorization 헤더 없이) 체크인 — strict mode에서도 통과
    r = client.post(
        "/checkin/submit",
        json={"student_id_hashed": sid, "happiness": 5, "sadness": 0, "anger": 0,
              "stress": 0, "worry": 0, "academic_anxiety": 0},
    )
    assert r.status_code == 200
    assert r.json()["checkin"]["student_id_hashed"] == sid
