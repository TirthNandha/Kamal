"""The Risk Engine — a transparent, deterministic miss-probability model.

This is Kamal's novel core, kept as a pure function so it is auditable and
testable (judges should be able to read the engine). It maps four interpretable
signals onto a 0–100 miss-probability and a Green/Amber/Red tier:

    score = 100 * ( w_effort   * effort_pressure
                  + w_deadline * deadline_proximity
                  + w_stake    * stakeholder_weight
                  + w_behavior * behavioral_factor )

Components (each normalized to 0..1):
  • effort_pressure    — remaining effort vs. free time before the deadline
                         (can the work even fit?). The dominant signal.
  • deadline_proximity — how close the hard deadline is (past due ⇒ 1.0).
  • stakeholder_weight — importance of who's depending on it (1..5 → 0.2..1.0).
  • behavioral_factor  — the user's historical tendency to slip (0..1).

Every input and component is returned in ``factors`` so the UI can show *why*.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

# Tunable model parameters (documented constants, not magic numbers).
REF_HOURS = 96.0  # deadlines within ~4 days start adding proximity pressure
W_EFFORT = 0.45
W_DEADLINE = 0.35
W_STAKE = 0.10
W_BEHAVIOR = 0.10

AMBER_THRESHOLD = 40
RED_THRESHOLD = 70


def _clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


@dataclass
class RiskComputation:
    """The full, transparent output of one risk computation."""

    score: int           # 0..100 miss-probability
    tier: str            # "green" | "amber" | "red"
    factors: dict        # every component + input, for the UI
    rationale: str = ""  # filled in by the Risk Monitor agent (Gemini)


def _tier(score: int) -> str:
    if score >= RED_THRESHOLD:
        return "red"
    if score >= AMBER_THRESHOLD:
        return "amber"
    return "green"


def compute_risk(
    *,
    now: datetime,
    hard_deadline: datetime | None,
    effort_remaining_minutes: int,
    free_minutes_before_deadline: int,
    max_stakeholder_importance: int = 2,
    behavioral_factor: float = 0.3,
) -> RiskComputation:
    """Compute the miss-probability score and tier for a single commitment."""
    # 1) Deadline proximity.
    if hard_deadline is None:
        deadline_proximity = 0.15
        hours_left = None
    else:
        hours_left = (hard_deadline - now).total_seconds() / 3600.0
        if hours_left <= 0:
            deadline_proximity = 1.0
        else:
            deadline_proximity = _clamp(1.0 - (hours_left / REF_HOURS))

    # 2) Effort pressure: remaining effort vs. usable free time before the deadline.
    free = max(free_minutes_before_deadline, 0)
    if effort_remaining_minutes <= 0:
        effort_pressure = 0.0
    elif free <= 0:
        effort_pressure = 1.0
    else:
        effort_pressure = _clamp(effort_remaining_minutes / free)

    # 3) Stakeholder weight.
    stakeholder_weight = _clamp(max_stakeholder_importance / 5.0)

    # 4) Behavioral factor.
    behavioral = _clamp(behavioral_factor)

    raw = (
        W_EFFORT * effort_pressure
        + W_DEADLINE * deadline_proximity
        + W_STAKE * stakeholder_weight
        + W_BEHAVIOR * behavioral
    )
    score = int(round(100 * raw))

    # Hard override: past due with work remaining is always Red.
    if hard_deadline is not None and hours_left is not None and hours_left <= 0 and effort_remaining_minutes > 0:
        score = max(score, 85)

    score = int(_clamp(score, 0, 100))
    factors = {
        "effort_pressure": round(effort_pressure, 3),
        "deadline_proximity": round(deadline_proximity, 3),
        "stakeholder_weight": round(stakeholder_weight, 3),
        "behavioral_factor": round(behavioral, 3),
        "weights": {
            "effort": W_EFFORT,
            "deadline": W_DEADLINE,
            "stakeholder": W_STAKE,
            "behavioral": W_BEHAVIOR,
        },
        "inputs": {
            "hours_left": round(hours_left, 1) if hours_left is not None else None,
            "effort_remaining_minutes": effort_remaining_minutes,
            "free_minutes_before_deadline": free,
            "max_stakeholder_importance": max_stakeholder_importance,
        },
    }
    return RiskComputation(score=score, tier=_tier(score), factors=factors)
