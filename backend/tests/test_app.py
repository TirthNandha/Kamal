"""Phase 0 smoke tests for the FastAPI app + store wiring.

Later phases add test_loop.py (the end-to-end Watcher→Planner→Risk→Executor loop).
"""

from fastapi.testclient import TestClient

from app.main import app
from app.models import User
from app.store import get_store, reset_store

client = TestClient(app)


def test_health_ok():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_meta_shape():
    r = client.get("/api/meta")
    assert r.status_code == 200
    body = r.json()
    for key in (
        "app_name",
        "version",
        "demo_mode",
        "gemini_configured",
        "oauth_configured",
        "store_backend",
    ):
        assert key in body


def test_unknown_api_returns_404():
    assert client.get("/api/definitely-not-here").status_code == 404


def test_spa_fallback_returns_200():
    # No built frontend in tests → helpful JSON; with a build → the SPA HTML.
    assert client.get("/").status_code == 200


def test_store_roundtrip():
    reset_store()
    store = get_store()
    user = store.save_user(User(email="t@example.com", name="Tester"))
    assert store.get_user(user.id) is not None
    assert store.get_user_by_email("t@example.com").id == user.id
