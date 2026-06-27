"""Demo routes: one-click setup and reset of the killer-demo state.

``/api/demo/seed`` makes the demo deterministic for judging: it ensures the demo
user exists, runs the Watcher over the seeded inbox, and plans every commitment —
so the cockpit is populated in a single call. ``/api/demo/reset`` clears it.
"""

from __future__ import annotations

from fastapi import APIRouter, Request

from app.agents import orchestrator
from app.demo.seed_data import DEMO_USER_ID, get_demo_user
from app.logging_config import get_logger
from app.runtime import resolve_user
from app.store import get_store

log = get_logger("routes.demo")
router = APIRouter(prefix="/demo", tags=["demo"])


@router.post("/seed")
def seed(request: Request) -> dict:
    """Run the full autonomous cycle for the killer demo (ingest→plan→score→escalate)."""
    # Prefer the logged-in user; otherwise use the demo user.
    user = resolve_user(request)
    get_store().reset_user_data(user.id)
    summary = orchestrator.run_full(user)
    summary["user_id"] = user.id
    log.info("Demo seeded for user %s: %s", user.id, summary["by_tier"])
    return summary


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
