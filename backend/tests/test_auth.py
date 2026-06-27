"""Tests for the auth routes (offline — no real Google calls)."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_me_unauthenticated():
    body = client.get("/api/auth/me").json()
    assert body["authenticated"] is False
    assert body["google_connected"] is False


def test_login_redirects_or_requires_config():
    # Robust to either state: unconfigured -> 503; configured -> redirect to Google.
    r = client.get("/api/auth/login", follow_redirects=False)
    if r.status_code == 503:
        assert "OAuth" in r.json()["detail"]
    else:
        assert r.status_code in (302, 307)
        assert "accounts.google.com" in r.headers["location"]


def test_logout_clears_session():
    r = client.post("/api/auth/logout")
    assert r.status_code == 200 and r.json()["ok"] is True
