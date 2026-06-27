"""Demo routes: one-click setup and reset of the killer-demo state.

``/api/demo/seed`` makes the demo deterministic for judging: it ensures the demo
user exists, runs the Watcher over the seeded inbox, and plans every commitment —
so the cockpit is populated in a single call. ``/api/demo/reset`` clears it.
"""

from __future__ import annotations

from fastapi import APIRouter, Request

from app.agents import planner, watcher
from app.demo.seed_data import DEMO_USER_ID, get_demo_user
from app.logging_config import get_logger
from app.runtime import resolve_user
from app.store import get_store

log = get_logger("routes.demo")
router = APIRouter(prefix="/demo", tags=["demo"])


@router.post("/seed")
def seed(request: Request) -> dict:
    """Populate the current (or demo) user with extracted + planned commitments."""
    # Prefer the logged-in user; otherwise use the demo user.
    user = resolve_user(request)
    store = get_store()
    store.reset_user_data(user.id)

    commitments = watcher.scan_inbox(user)
    for commitment in commitments:
        planner.plan_commitment(user, commitment)

    log.info("Demo seeded for user %s: %d commitments", user.id, len(commitments))
    return {
        "user_id": user.id,
        "commitments_created": len(commitments),
        "titles": [c.title for c in commitments],
    }


@router.post("/reset")
def reset(request: Request) -> dict:
    user = resolve_user(request)
    get_store().reset_user_data(user.id)
    return {"ok": True, "user_id": user.id}


@router.get("/status")
def status() -> dict:
    store = get_store()
    user = store.get_user(DEMO_USER_ID) or store.save_user(get_demo_user())
    commitments = store.list_commitments(user.id)
    return {
        "demo_user": user.id,
        "commitments": len(commitments),
        "planned": sum(1 for c in commitments if store.get_plan_for_commitment(c.id)),
    }
