"""Commitment routes: list, detail, manual create, plan, delete."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from app.agents import negotiator, planner
from app.logging_config import get_logger
from app.models import Commitment, CommitmentSource
from app.runtime import resolve_user
from app.store import get_store
from app.views import action_view, commitment_view

log = get_logger("routes.commitments")
router = APIRouter(prefix="/commitments", tags=["commitments"])


class ManualCommitment(BaseModel):
    title: str
    description: str = ""
    hard_deadline: datetime | None = None
    estimated_effort_minutes: int = 60


@router.get("")
def list_commitments(request: Request) -> dict:
    user = resolve_user(request)
    items = get_store().list_commitments(user.id)
    return {"commitments": [commitment_view(c) for c in items]}


@router.post("")
def create_commitment(request: Request, body: ManualCommitment) -> dict:
    user = resolve_user(request)
    commitment = Commitment(
        user_id=user.id,
        title=body.title,
        description=body.description,
        source=CommitmentSource.MANUAL,
        hard_deadline=body.hard_deadline,
        estimated_effort_minutes=body.estimated_effort_minutes,
    )
    get_store().save_commitment(commitment)
    return commitment_view(commitment)


@router.get("/{commitment_id}")
def get_commitment(request: Request, commitment_id: str) -> dict:
    user = resolve_user(request)
    commitment = get_store().get_commitment(commitment_id)
    if not commitment or commitment.user_id != user.id:
        raise HTTPException(status_code=404, detail="Commitment not found")
    return commitment_view(commitment)


@router.post("/{commitment_id}/plan")
def plan_commitment(request: Request, commitment_id: str) -> dict:
    user = resolve_user(request)
    commitment = get_store().get_commitment(commitment_id)
    if not commitment or commitment.user_id != user.id:
        raise HTTPException(status_code=404, detail="Commitment not found")
    planner.plan_commitment(user, commitment)
    return commitment_view(commitment)


@router.post("/{commitment_id}/negotiate")
def negotiate(request: Request, commitment_id: str) -> dict:
    """Have the Negotiator draft an extension/reschedule request (staged for approval)."""
    user = resolve_user(request)
    commitment = get_store().get_commitment(commitment_id)
    if not commitment or commitment.user_id != user.id:
        raise HTTPException(status_code=404, detail="Commitment not found")
    action = negotiator.draft_extension(user, commitment)
    return action_view(action)


@router.delete("/{commitment_id}")
def delete_commitment(request: Request, commitment_id: str) -> dict:
    user = resolve_user(request)
    commitment = get_store().get_commitment(commitment_id)
    if not commitment or commitment.user_id != user.id:
        raise HTTPException(status_code=404, detail="Commitment not found")
    get_store().delete_commitment(commitment_id)
    return {"ok": True}
