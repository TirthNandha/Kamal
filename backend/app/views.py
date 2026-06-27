"""Response shaping helpers — turn domain objects into JSON-able API views."""

from __future__ import annotations

from app.models import Action, Commitment, Plan, RiskScore
from app.store import get_store


def commitment_view(commitment: Commitment, *, include_plan: bool = True) -> dict:
    """A commitment with its plan and latest risk score attached."""
    store = get_store()
    plan: Plan | None = store.get_plan_for_commitment(commitment.id) if include_plan else None
    history: list[RiskScore] = store.list_risk_history(commitment.id)
    latest = history[-1] if history else None
    return {
        "commitment": commitment.model_dump(mode="json"),
        "plan": plan.model_dump(mode="json") if plan else None,
        "risk": latest.model_dump(mode="json") if latest else None,
        "risk_history": [r.model_dump(mode="json") for r in history],
    }


def action_view(action: Action) -> dict:
    return action.model_dump(mode="json")
