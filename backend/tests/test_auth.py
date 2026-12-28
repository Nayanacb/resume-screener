from tests.conftest import register_and_login


def reg(client, **over):
    body = {"full_name": "Asha Rao", "email": "asha@example.com", "password": "Secret123", "confirm_password": "Secret123"}
    body.update(over)
    return client.post("/api/auth/register", json=body)


def test_register_returns_dev_token_and_does_not_claim_email_sent(client):
    r = reg(client)
    assert r.status_code == 201
    body = r.json()
    assert body["email_sent"] is False and body["dev_mode"] is True and body["dev_token"]
    assert "hashed_password" not in r.text


def test_register_validation(client):
    assert reg(client, email="not-an-email").status_code == 422
    assert reg(client, password="short1", confirm_password="short1").status_code == 422
    assert reg(client, password="NoDigitsHere", confirm_password="NoDigitsHere").status_code == 422
    r = reg(client, confirm_password="Different123")
    assert r.status_code == 422 and "match" in r.json()["detail"].lower()
    assert reg(client, full_name="").status_code == 422


def test_duplicate_email_rejected(client):
    assert reg(client).status_code == 201
    assert reg(client, email="ASHA@example.com").status_code == 409


def test_login_requires_verification_then_succeeds(client):
    token = reg(client).json()["dev_token"]
    r = client.post("/api/auth/login", json={"email": "asha@example.com", "password": "Secret123"})
    assert r.status_code == 403
    assert client.post("/api/auth/verify-email", json={"token": token}).status_code == 200
    # tokens are single-use
    assert client.post("/api/auth/verify-email", json={"token": token}).status_code == 400
    r = client.post("/api/auth/login", json={"email": "asha@example.com", "password": "Secret123"})
    assert r.status_code == 200
    assert r.json()["user"]["email"] == "asha@example.com"


def test_wrong_password_and_unknown_user(client):
    register_and_login(client)
    assert client.post("/api/auth/login", json={"email": "user@example.com", "password": "wrong"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "x"}).status_code == 401


def test_protected_routes_require_token(client):
    assert client.get("/api/resumes").status_code == 401
    assert client.get("/api/dashboard/summary", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_logout_revokes_token(client, auth):
    assert client.get("/api/auth/me", headers=auth).status_code == 200
    assert client.post("/api/auth/logout", headers=auth).status_code == 200
    assert client.get("/api/auth/me", headers=auth).status_code == 401


def test_forgot_and_reset_password_flow(client, auth):
    r = client.post("/api/auth/forgot-password", json={"email": "user@example.com"})
    assert r.status_code == 200
    token = r.json()["dev_token"]
    # unknown e-mail gets the same generic response, no token (no account enumeration)
    r2 = client.post("/api/auth/forgot-password", json={"email": "ghost@example.com"})
    assert r2.status_code == 200 and r2.json()["dev_token"] is None
    r = client.post("/api/auth/reset-password", json={"token": token, "password": "NewPass456", "confirm_password": "NewPass456"})
    assert r.status_code == 200
    assert client.get("/api/auth/me", headers=auth).status_code == 401  # old sessions invalidated
    assert client.post("/api/auth/login", json={"email": "user@example.com", "password": "NewPass456"}).status_code == 200
    assert client.post("/api/auth/reset-password", json={"token": token, "password": "Other4567", "confirm_password": "Other4567"}).status_code == 400


def test_profile_update_change_password_delete(client, auth):
    r = client.put("/api/users/me", headers=auth, json={"full_name": "New Name", "headline": "ML student",
                                                         "linkedin_url": "https://linkedin.com/in/x"})
    assert r.status_code == 200 and r.json()["full_name"] == "New Name"
    assert r.json()["profile"]["headline"] == "ML student"
    bad = client.post("/api/users/me/change-password", headers=auth,
                      json={"current_password": "nope", "new_password": "Another123", "confirm_password": "Another123"})
    assert bad.status_code == 400
    ok = client.post("/api/users/me/change-password", headers=auth,
                     json={"current_password": "Passw0rd!", "new_password": "Another123", "confirm_password": "Another123"})
    assert ok.status_code == 200
    h = {"Authorization": "Bearer " + client.post("/api/auth/login", json={"email": "user@example.com", "password": "Another123"}).json()["access_token"]}
    assert client.request("DELETE", "/api/users/me", headers=h, json={"password": "Another123"}).status_code == 200
    assert client.post("/api/auth/login", json={"email": "user@example.com", "password": "Another123"}).status_code == 401


def test_rate_limit(client, monkeypatch):
    from app.core import rate_limit
    from app.core.config import get_settings
    monkeypatch.setattr(get_settings(), "RATE_LIMIT_ENABLED", True)
    monkeypatch.setattr(get_settings(), "AUTH_RATE_LIMIT", 3)
    rate_limit.reset_rate_limits()
    codes = [client.post("/api/auth/login", json={"email": "a@example.com", "password": "x"}).status_code for _ in range(5)]
    rate_limit.reset_rate_limits()
    assert codes[:3] == [401, 401, 401] and codes[3] == 429
