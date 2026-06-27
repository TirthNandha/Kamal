"""score_risk tool — the deterministic Risk Engine, exposed as a callable tool.

Thin wrapper over :func:`app.agents.risk_engine.compute_risk` so Gemini (and the
Orchestrator) can invoke the engine via function-calling and inspect the factors.
"""

from __future__ import annotations

from datetime import timedelta

from app.agents.risk_engine import compute_risk
from app.models import utcnow


def score_risk(
    *,
    hours_left: float,
    effort_remaining_minutes: int,
    free_minutes_before_deadline: int,
    max_stakeholder_importance: int = 2,
    behavioral_factor: float = 0.3,
) -> dict:
    """Compute miss-probability (0–100), tier, and the contributing factors."""
    now = utcnow()
    comp = compute_risk(
        now=now,
        hard_deadline=now + timedelta(hours=hours_left),
        effort_remaining_minutes=effort_remaining_minutes,
        free_minutes_before_deadline=free_minutes_before_deadline,
        max_stakeholder_importance=max_stakeholder_importance,
        behavioral_factor=behavioral_factor,
    )
    return {"score": comp.score, "tier": comp.tier, "factors": comp.factors}
