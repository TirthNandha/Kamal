"""Agent routes: trigger ingestion and planning.

Phase 3 extends this with risk scoring and the full Orchestrator run.
"""

from __future__ import annotations

from fastapi import APIRouter, Request

from app.agents import planner, watcher
from app.logging_config import get_logger
from app.runtime import resolve_user
from app.store import get_store
from app.views import commitment_view

log = get_logger("routes.agents")
router = APIRouter(prefix="/agents", tags=["agents"])


@router.post("/scan-gmail")
def scan_gmail(request: Request) -> dict:
    """Run the Watcher over the inbox (seeded or real) to extract commitments."""
    user = resolve_user(request)
    commitments = watcher.scan_inbox(user)
    return {"found": len(commitments), "commitments": [commitment_view(c) for c in commitments]}


@router.post("/plan-all")
def plan_all(request: Request) -> dict:
    """Build a plan for every commitment that doesn't have one yet."""
    user = resolve_user(request)
    store = get_store()
    planned = 0
    for commitment in store.list_commitments(user.id):
        if store.get_plan_for_commitment(commitment.id) is None:
            planner.plan_commitment(user, commitment)
            planned += 1
    return {"planned": planned}
