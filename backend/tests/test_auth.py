"""Auth + RBAC 테스트."""


def test_bootstrap_admin_first_time(client) -> None:
    r = client.post("/auth/bootstrap_admin", json={"email": "admin@school.kr", "password": "verysecret1"})
    assert r.status_code == 200
    body = r.json()
    assert body["role"] == "admin"


def test_bootstrap_admin_blocked_if_admin_exists(client) -> None:
    client.post("/auth/bootstrap_admin", json={"email": "a@s.kr", "password": "verysecret1"})
    r = client.post("/auth/bootstrap_admin", json={"email": "a2@s.kr", "password": "verysecret1"})
    assert r.status_code == 403


def test_login_returns_jwt_and_me_works(client) -> None:
    client.post("/auth/bootstrap_admin", json={"email": "admin@s.kr", "password": "verysecret1"})
    login = client.post("/auth/login", json={"email": "admin@s.kr", "password": "verysecret1"})
    assert login.status_code == 200
    token = login.json()["access_token"]
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "admin@s.kr"


def test_login_wrong_password_rejected(client) -> None:
    client.post("/auth/bootstrap_admin", json={"email": "x@s.kr", "password": "verysecret1"})
    r = client.post("/auth/login", json={"email": "x@s.kr", "password": "wrongpassword"})
    assert r.status_code == 401


def test_me_requires_token(client) -> None:
    r = client.get("/auth/me")
    assert r.status_code == 401


def test_register_requires_admin(client) -> None:
    # bootstrap student-like user
    client.post("/auth/bootstrap_admin", json={"email": "ad@s.kr", "password": "verysecret1"})
    # token for admin
    tok = client.post("/auth/login", json={"email": "ad@s.kr", "password": "verysecret1"}).json()["access_token"]
    # register student via admin
    r = client.post(
        "/auth/register",
        headers={"Authorization": f"Bearer {tok}"},
        json={"email": "stu1@s.kr", "password": "studentpass1", "role": "student", "grade": 9},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["role"] == "student"
    assert body["student_id_hashed"] is not None  # auto-derived

    # non-admin cannot register
    stu_tok = client.post("/auth/login", json={"email": "stu1@s.kr", "password": "studentpass1"}).json()["access_token"]
    r2 = client.post(
        "/auth/register",
        headers={"Authorization": f"Bearer {stu_tok}"},
        json={"email": "stu2@s.kr", "password": "studentpass1", "role": "student"},
    )
    assert r2.status_code == 403


def test_admin_anonymize_endpoint_requires_admin(client) -> None:
    # no auth
    r = client.post("/admin/anonymize/run")
    assert r.status_code == 401

    # student auth → 403
    client.post("/auth/bootstrap_admin", json={"email": "ad@s.kr", "password": "verysecret1"})
    tok = client.post("/auth/login", json={"email": "ad@s.kr", "password": "verysecret1"}).json()["access_token"]
    client.post(
        "/auth/register",
        headers={"Authorization": f"Bearer {tok}"},
        json={"email": "stu@s.kr", "password": "studentpass1", "role": "student"},
    )
    stu_tok = client.post("/auth/login", json={"email": "stu@s.kr", "password": "studentpass1"}).json()["access_token"]
    r2 = client.post("/admin/anonymize/run", headers={"Authorization": f"Bearer {stu_tok}"})
    assert r2.status_code == 403

    # admin → 200
    r3 = client.post("/admin/anonymize/run", headers={"Authorization": f"Bearer {tok}"})
    assert r3.status_code == 200
    body = r3.json()
    assert "checkins_anonymized" in body
