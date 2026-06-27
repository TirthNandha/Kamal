#!/usr/bin/env python3
"""Smoke test for Kamal's core wiring.

Checks (each degrades gracefully):
  1. Config loads; store round-trips a user.
  2. Gemini function-calling round-trip via the real agent loop (if GEMINI_API_KEY set).
  3. Google OAuth configured? (reports status; full login is verified in a browser.)

Run:  backend/.venv/bin/python scripts/smoke_test.py
"""

from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.config import settings  # noqa: E402
from app.gemini.client import gemini_available  # noqa: E402
from app.google.oauth import oauth_configured  # noqa: E402
from app.models import User  # noqa: E402
from app.store import get_store  # noqa: E402
from app.tools.base import Tool, ToolRegistry  # noqa: E402


def check_store() -> None:
    store = get_store()
    user = store.save_user(User(email="smoke@example.com", name="Smoke Test"))
    assert store.get_user(user.id) and store.get_user(user.id).email == "smoke@example.com"
    print(f"[1] store [{settings.store_backend}] roundtrip OK (user {user.id})")


def check_gemini() -> None:
    if not gemini_available():
        print("[2] Gemini SKIPPED — set GEMINI_API_KEY in .env to verify the round-trip.")
        return
    from app.gemini.function_calling import run_tool_loop

    registry = ToolRegistry(
        [
            Tool(
                name="add",
                description="Add two integers and return the sum.",
                parameters={
                    "type": "object",
                    "properties": {"a": {"type": "integer"}, "b": {"type": "integer"}},
                    "required": ["a", "b"],
                },
                func=lambda a, b: a + b,
            )
        ]
    )
    result = run_tool_loop(
        user_message="Use the add tool to compute 17 + 25, then tell me the result.",
        registry=registry,
    )
    called = [(c.name, c.args, c.result) for c in result.tool_calls]
    print(f"[2] Gemini function-calling OK — tool_calls={called}")
    print(f"    final answer: {result.text[:100]!r}")
    assert any(c.name == "add" for c in result.tool_calls), "model did not call the tool"
    assert any(c.result.get("result") == 42 for c in result.tool_calls), "wrong tool result"


def check_oauth() -> None:
    if oauth_configured():
        print("[3] Google OAuth configured — connect an account in the browser to verify.")
    else:
        print("[3] Google OAuth NOT configured (optional now; set client id/secret to connect).")


def main() -> int:
    print(f"== {settings.app_name} smoke test (env={settings.app_env}) ==")
    check_store()
    check_gemini()
    check_oauth()
    print("\nSmoke test PASSED ✅")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
