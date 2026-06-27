"""Agent routes: trigger ingestion and planning.

Phase 3 extends this with risk scoring and the full Orchestrator run.
"""

from __future__ import annotations

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.agents import orchestrator, planner, risk_monitor, watcher
from app.logging_config import get_logger
from app.runtime import resolve_user
from app.store import get_store
from app.views import commitment_view

log = get_logger("routes.agents")
router = APIRouter(prefix="/agents", tags=["agents"])


class AskRequest(BaseModel):
    message: str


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


@router.post("/run")
def run_full(request: Request) -> dict:
    """Full autonomous cycle: ingest → plan → score → escalate."""
    user = resolve_user(request)
    return orchestrator.run_full(user)


@router.post("/cycle")
def run_cycle(request: Request) -> dict:
    """Re-score existing commitments and escalate (monitoring pass, no new ingest)."""
    user = resolve_user(request)
    return orchestrator.run_cycle(user)


@router.post("/assess")
def assess(request: Request) -> dict:
    """Re-score risk for every commitment without taking actions."""
    user = resolve_user(request)
    scores = risk_monitor.assess_all(user)
    return {"assessed": len(scores), "scores": [s.model_dump(mode="json") for s in scores]}


@router.post("/ask")
def ask(request: Request, body: AskRequest) -> dict:
    """Ask Kamal — Gemini autonomously uses the read toolbelt to answer."""
    user = resolve_user(request)
    return orchestrator.run_autonomous(user, body.message)
