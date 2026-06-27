"""Action routes — the autonomy audit trail + the Approvals tray.

GET  /api/actions          → all actions (Agent Activity Feed)
GET  /api/actions/pending  → proposed actions awaiting a decision (Approvals tray)
POST /api/actions/{id}/approve  → execute the staged side effect
POST /api/actions/{id}/decline  → dismiss it
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from app.agents import executor
from app.logging_config import get_logger
from app.models import ActionStatus
from app.runtime import resolve_user
from app.store import get_store
from app.views import action_view

log = get_logger("routes.actions")
router = APIRouter(prefix="/actions", tags=["actions"])


@router.get("")
def list_actions(request: Request) -> dict:
    user = resolve_user(request)
    actions = get_store().list_actions(user.id)
    return {"actions": [action_view(a) for a in actions]}


@router.get("/pending")
def pending_actions(request: Request) -> dict:
    user = resolve_user(request)
    actions = [a for a in get_store().list_actions(user.id) if a.status == ActionStatus.PROPOSED]
    return {"actions": [action_view(a) for a in actions]}


@router.post("/{action_id}/approve")
def approve_action(request: Request, action_id: str) -> dict:
    user = resolve_user(request)
    action = executor.approve(user, action_id)
    if action is None:
        raise HTTPException(status_code=404, detail="Action not found")
    return action_view(action)


@router.post("/{action_id}/decline")
def decline_action(request: Request, action_id: str) -> dict:
    user = resolve_user(request)
    action = executor.decline(user, action_id)
    if action is None:
        raise HTTPException(status_code=404, detail="Action not found")
    return action_view(action)
