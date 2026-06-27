#!/usr/bin/env python3
"""Smoke test for Kamal's core wiring.

Phase 0: verifies config loads, the store works, and the app imports.
Phase 1 expands this to prove Gemini connectivity (a function-calling round-trip)
and each Google integration (Gmail/Calendar/Firestore).

Run:  backend/.venv/bin/python scripts/smoke_test.py
"""

from __future__ import annotations

import pathlib
import sys

# Make the backend package importable when run from the repo root.
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.config import settings  # noqa: E402
from app.models import User  # noqa: E402
from app.store import get_store  # noqa: E402


def main() -> int:
    print(f"== {settings.app_name} smoke test ==")
    print(f"env            : {settings.app_env}")
    print(f"demo_mode      : {settings.demo_mode}")
    print(f"store_backend  : {settings.store_backend}")
    print(f"gemini_config  : {settings.gemini_configured}")
    print(f"oauth_config   : {settings.oauth_configured}")

    store = get_store()
    user = store.save_user(User(email="smoke@example.com", name="Smoke Test"))
    fetched = store.get_user(user.id)
    assert fetched is not None and fetched.email == "smoke@example.com"
    print(f"store roundtrip: OK (saved + fetched user {user.id})")

    print("\nPhase 0 smoke test PASSED ✅")
    if not settings.gemini_configured:
        print("note: set GEMINI_API_KEY in .env to enable the Gemini round-trip (Phase 1).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
