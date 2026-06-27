"""Planner Agent — turns a commitment into a time-boxed plan.

Two stages:
  1. Decompose (Gemini structured output): break the commitment into ordered,
     effort-estimated subtasks with dependencies.
  2. Schedule (deterministic): greedily place each subtask into the user's real
     open calendar slots before the deadline, honoring dependencies. The
     scheduling is plain, explainable Python — not an LLM guess — so the plan is
     reproducible and auditable.

Contract:
  inputs : a User and a Commitment
  tools  : read_calendar_freebusy (via free_intervals)
  output : a Plan (saved to the store)
"""

from __future__ import annotations

from datetime import datetime, timedelta

from app.gemini.client import gemini_available
from app.gemini.function_calling import generate_json
from app.gemini.schemas import PlanResult, PlannedSubtask
from app.logging_config import get_logger
from app.models import Commitment, Plan, Subtask, User, utcnow
from app.store import get_store
from app.tools.calendar_tools import free_intervals
from app.util.timeslots import Interval

log = get_logger("agent.planner")

_SYSTEM = (
    "You are the Planner of Kamal, an autonomous chief-of-staff. Given a single "
    "commitment, decompose it into 2-6 concrete, ordered subtasks a person would "
    "actually do. Estimate effort per subtask in minutes (realistic, not optimistic) "
    "and express dependencies via 0-based indices. Keep subtasks crisp and actionable."
)


def _decompose(commitment: Commitment) -> PlanResult:
    if gemini_available():
        deadline = commitment.hard_deadline.isoformat() if commitment.hard_deadline else "none"
        prompt = (
            f"Commitment: {commitment.title}\n"
            f"Details: {commitment.description or '(none)'}\n"
            f"Hard deadline: {deadline}\n"
            f"Total estimated effort: {commitment.estimated_effort_minutes} minutes\n\n"
            "Decompose this into subtasks."
        )
        try:
            return generate_json(
                prompt=prompt, response_schema=PlanResult, tier="fast", system_instruction=_SYSTEM
            )
        except Exception as exc:  # noqa: BLE001 - rate limit / quota / transient
            log.warning("Planner decomposition via Gemini failed: %s", exc)

    # Fallback: canned subtasks for the demo, else a single block.
    from app.demo.canned import canned_subtasks

    canned = canned_subtasks(commitment.source_ref)
    if canned:
        log.info("Planner using canned subtasks for '%s'.", commitment.title)
        return PlanResult(subtasks=canned, rationale="canned demo decomposition")
    return PlanResult(
        subtasks=[PlannedSubtask(title=commitment.title, effort_minutes=commitment.estimated_effort_minutes)],
        rationale="Single-block fallback.",
    )


def _topo_order(subtasks: list[PlannedSubtask]) -> list[int]:
    """Return subtask indices in dependency-respecting order (Kahn's algorithm)."""
    n = len(subtasks)
    # Build edges dep -> node; a node's indegree counts its prerequisites.
    indeg = [0] * n
    adj: list[list[int]] = [[] for _ in range(n)]
    for node, st in enumerate(subtasks):
        for dep in st.depends_on:
            if 0 <= dep < n and dep != node:
                adj[dep].append(node)
                indeg[node] += 1
    queue = [i for i in range(n) if indeg[i] == 0]
    order: list[int] = []
    while queue:
        node = queue.pop(0)
        order.append(node)
        for nxt in adj[node]:
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                queue.append(nxt)
    if len(order) != n:  # cycle — fall back to natural order
        return list(range(n))
    return order


class _SlotPool:
    """A mutable pool of free intervals that hands out time blocks earliest-first."""

    def __init__(self, slots: list[Interval]) -> None:
        # Copy so we can mutate start as we allocate.
        self._slots = [Interval(s.start, s.end) for s in sorted(slots, key=lambda s: s.start)]

    def allocate(self, earliest: datetime, minutes: int) -> tuple[datetime, datetime] | None:
        """Reserve ``minutes`` at the earliest available time >= ``earliest``."""
        best_partial: Interval | None = None
        for slot in self._slots:
            usable_start = max(slot.start, earliest)
            if usable_start >= slot.end:
                continue
            available = int((slot.end - usable_start).total_seconds() // 60)
            if available >= minutes:
                block_start, block_end = usable_start, usable_start + timedelta(minutes=minutes)
                slot.start = block_end  # consume
                return block_start, block_end
            if best_partial is None and available > 0:
                best_partial = slot
        # No slot fully fits; use the earliest partial slot (plan is a guide).
        if best_partial is not None:
            usable_start = max(best_partial.start, earliest)
            block_start, block_end = usable_start, best_partial.end
            best_partial.start = best_partial.end
            return block_start, block_end
        return None


def _horizon_days(commitment: Commitment) -> int:
    if commitment.hard_deadline:
        days = (commitment.hard_deadline - utcnow()).days
        return max(1, min(days + 1, 14))
    return 7


def plan_commitment(user: User, commitment: Commitment) -> Plan:
    """Decompose + schedule a commitment, returning (and saving) a Plan."""
    decomposition = _decompose(commitment)
    planned = decomposition.subtasks or [
        PlannedSubtask(title=commitment.title, effort_minutes=commitment.estimated_effort_minutes)
    ]

    # Build domain subtasks and resolve dependency indices to ids.
    subtasks = [Subtask(title=p.title.strip() or "Subtask", effort_minutes=max(5, p.effort_minutes)) for p in planned]
    for st, p in zip(subtasks, planned):
        st.dependencies = [subtasks[i].id for i in p.depends_on if 0 <= i < len(subtasks)]

    # Schedule into real free slots.
    pool = _SlotPool(free_intervals(user, days_ahead=_horizon_days(commitment)))
    ends: dict[int, datetime] = {}
    for idx in _topo_order(planned):
        earliest = utcnow()
        for dep in planned[idx].depends_on:
            if dep in ends:
                earliest = max(earliest, ends[dep])
        block = pool.allocate(earliest, subtasks[idx].effort_minutes)
        if block:
            subtasks[idx].scheduled_start, subtasks[idx].scheduled_end = block
            ends[idx] = block[1]

    plan = Plan(commitment_id=commitment.id, user_id=user.id, subtasks=subtasks)
    get_store().save_plan(plan)
    scheduled = sum(1 for s in subtasks if s.scheduled_start)
    log.info(
        "Planner built plan for '%s': %d subtasks, %d scheduled",
        commitment.title,
        len(subtasks),
        scheduled,
    )
    return plan
