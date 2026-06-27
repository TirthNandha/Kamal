"""Risk Monitor Agent — scores every commitment's miss-probability.

Gathers the live inputs (remaining effort from the plan, free calendar time
before the deadline, stakeholder importance, behavioral history), runs the
deterministic :mod:`app.agents.risk_engine`, asks Gemini for a one-line
human rationale, persists a :class:`RiskScore` to the risk history (powering the
Risk Radar), and updates the commitment's tier.

Contract:
  inputs : a User and a Commitment
  tools  : read_calendar_freebusy (free time), score_risk (the engine)
  output : a RiskScore (saved); commitment.current_risk_score/tier updated
"""

from __future__ import annotations

from datetime import datetime

from app.agents.risk_engine import RiskComputation, compute_risk
from app.gemini.client import gemini_available
from app.gemini.function_calling import generate_text
from app.logging_config import get_logger
from app.models import Commitment, RiskScore, RiskTier, User, utcnow
from app.store import get_store
from app.tools.calendar_tools import free_intervals

log = get_logger("agent.risk")


def _behavioral_factor(user: User) -> float:
    """Estimate the user's slip tendency from history (default 0.3)."""
    from app.models import CommitmentStatus

    commitments = get_store().list_commitments(user.id)
    finished = [c for c in commitments if c.status in (CommitmentStatus.DONE, CommitmentStatus.MISSED)]
    if not finished:
        return 0.3
    missed = sum(1 for c in finished if c.status == CommitmentStatus.MISSED)
    return round(0.2 + 0.6 * (missed / len(finished)), 3)


def _effort_remaining(commitment: Commitment) -> int:
    plan = get_store().get_plan_for_commitment(commitment.id)
    if plan and plan.subtasks:
        return sum(s.effort_minutes for s in plan.subtasks if not s.done)
    return commitment.estimated_effort_minutes


def _free_minutes_before(user: User, deadline: datetime | None) -> int:
    """Sum of open work minutes available before the deadline."""
    if deadline is None:
        return sum(s.minutes for s in free_intervals(user, days_ahead=7))
    horizon = max(1, min((deadline - utcnow()).days + 1, 14))
    total = 0
    for slot in free_intervals(user, days_ahead=horizon):
        end = min(slot.end, deadline)
        if end > slot.start:
            total += int((end - slot.start).total_seconds() // 60)
    return total


def _template_rationale(comp: RiskComputation) -> str:
    """A cheap, no-LLM rationale (used for low-risk items to save quota)."""
    f = comp.factors.get("inputs", {})
    return (
        f"On track — {f.get('free_minutes_before_deadline', 0)} min free vs "
        f"{f.get('effort_remaining_minutes', 0)} min of work before the deadline."
    )


def _rationale(commitment: Commitment, comp: RiskComputation) -> str:
    # Save free-tier quota: only spend a Gemini call explaining elevated risk.
    if comp.tier == "green":
        return _template_rationale(comp)
    if not gemini_available():
        return _template_rationale(comp)
    f = comp.factors
    prompt = (
        f"Commitment: {commitment.title}\n"
        f"Miss-probability score: {comp.score}/100 (tier {comp.tier}).\n"
        f"Signals: effort_pressure={f['effort_pressure']}, "
        f"deadline_proximity={f['deadline_proximity']}, "
        f"hours_left={f['inputs']['hours_left']}, "
        f"free_minutes={f['inputs']['free_minutes_before_deadline']}, "
        f"effort_remaining={f['inputs']['effort_remaining_minutes']}.\n\n"
        "In ONE concise sentence (max 22 words), explain to the user why this risk "
        "level, referencing the dominant factor. No preamble."
    )
    try:
        return generate_text(prompt=prompt, tier="fast", temperature=0.3).strip()
    except Exception as exc:  # noqa: BLE001
        log.warning("rationale generation failed: %s", exc)
        return ""


def assess(user: User, commitment: Commitment) -> RiskScore:
    """Compute, explain, and persist the risk for one commitment."""
    max_importance = max((s.importance for s in commitment.stakeholders), default=2)
    comp = compute_risk(
        now=utcnow(),
        hard_deadline=commitment.hard_deadline,
        effort_remaining_minutes=_effort_remaining(commitment),
        free_minutes_before_deadline=_free_minutes_before(user, commitment.hard_deadline),
        max_stakeholder_importance=max_importance,
        behavioral_factor=_behavioral_factor(user),
    )
    comp.rationale = _rationale(commitment, comp)

    score = RiskScore(
        commitment_id=commitment.id,
        user_id=user.id,
        score=comp.score,
        tier=RiskTier(comp.tier),
        factors=comp.factors,
        rationale=comp.rationale,
    )
    store = get_store()
    store.add_risk_score(score)

    commitment.current_risk_score = comp.score
    commitment.risk_tier = RiskTier(comp.tier)
    commitment.updated_at = utcnow()
    store.save_commitment(commitment)

    log.info("Risk '%s' -> %d (%s)", commitment.title, comp.score, comp.tier)
    return score


def assess_all(user: User) -> list[RiskScore]:
    """Assess every active commitment for the user."""
    return [assess(user, c) for c in get_store().list_commitments(user.id)]
