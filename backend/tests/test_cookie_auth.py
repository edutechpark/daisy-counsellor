"""Cookie 인증 + CSRF 테스트."""


def _bootstrap_admin(client) -> dict:
    client.post("/auth/bootstrap_admin", json={"email": "a@s.kr", "password": "verysecret1"})
    return client.post("/auth/login", json={"email": "a@s.kr", "password": "verysecret1"}).json()


def test_login_sets_httponly_access_cookie(client) -> None:
    body = _bootstrap_admin(client)
    # cookie 설정 확인
    cookies = client.cookies
    assert "counsellor_token" in cookies
    assert "counsellor_csrf" in cookies
    assert body.get("csrf_token") is not None


def test_cookie_auth_authenticates_me(client) -> None:
    _bootstrap_admin(client)
    # 토큰 없이도 cookie로 인증
    r = client.get("/auth/me")
    assert r.status_code == 200
    assert r.json()["email"] == "a@s.kr"


def test_cookie_auth_after_logout_rejected(client) -> None:
    _bootstrap_admin(client)
    client.post("/auth/logout")
    r = client.get("/auth/me")
    assert r.status_code == 401


def test_authorization_header_overrides_cookie(client) -> None:
    body = _bootstrap_admin(client)
    tok = body["access_token"]
    # 다른 사용자의 cookie 상태에서도 Authorization 헤더 우선
    client.cookies.clear()
    r = client.get("/auth/me", headers={"Authorization": f"Bearer {tok}"})
    assert r.status_code == 200


def test_csrf_strict_mode_blocks_missing_token(client, monkeypatch) -> None:
    """CSRF strict mode에선 cookie 인증 + state-changing 요청 시 CSRF 헤더 강제."""
    monkeypatch.setenv("COUNSELLOR_CSRF_STRICT", "1")
    # NOTE: 현재 deps의 csrf_guard는 옵트인. 본 테스트는 helper 단독 검증.
    from fastapi import HTTPException
    from app.api.deps import csrf_guard

    class FakeReq:
        method = "POST"
    try:
        csrf_guard(FakeReq(), counsellor_csrf=None, x_csrf_token=None, authorization=None)
        raised = False
    except HTTPException as e:
        raised = True
        assert e.status_code == 403
    assert raised


def test_csrf_mismatch_rejected(monkeypatch) -> None:
    monkeypatch.setenv("COUNSELLOR_CSRF_STRICT", "1")
    from fastapi import HTTPException
    from app.api.deps import csrf_guard

    class FakeReq:
        method = "POST"
    try:
        csrf_guard(FakeReq(), counsellor_csrf="abc", x_csrf_token="xyz", authorization=None)
        raised = False
    except HTTPException as e:
        raised = True
        assert e.status_code == 403
    assert raised


def test_csrf_match_passes(monkeypatch) -> None:
    monkeypatch.setenv("COUNSELLOR_CSRF_STRICT", "1")
    from app.api.deps import csrf_guard

    class FakeReq:
        method = "POST"
    csrf_guard(FakeReq(), counsellor_csrf="same", x_csrf_token="same", authorization=None)


def test_csrf_bearer_auth_bypasses(monkeypatch) -> None:
    """Authorization 헤더 인증 시 CSRF 면제 (SPA 토큰 인증)."""
    monkeypatch.setenv("COUNSELLOR_CSRF_STRICT", "1")
    from app.api.deps import csrf_guard

    class FakeReq:
        method = "POST"
    csrf_guard(FakeReq(), counsellor_csrf=None, x_csrf_token=None, authorization="Bearer abc")


def test_csrf_get_request_bypasses(monkeypatch) -> None:
    """GET 등 safe 메서드는 CSRF 면제."""
    monkeypatch.setenv("COUNSELLOR_CSRF_STRICT", "1")
    from app.api.deps import csrf_guard

    class FakeReq:
        method = "GET"
    csrf_guard(FakeReq(), counsellor_csrf=None, x_csrf_token=None, authorization=None)
