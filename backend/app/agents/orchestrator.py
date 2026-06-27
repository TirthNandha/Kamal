"""Orchestrator — the control loop that coordinates all agents.

It owns the per-user cycle and decides which agent runs next:

    Watcher (ingest) → Planner (decompose+schedule) → Risk Monitor (score)
                     → Executor (escalate: nudge→draft→do, through approval gates)

Three entrypoints:
  • run_full(user)       — a complete cycle: ingest, plan, score, and escalate.
  • run_cycle(user)      — re-score existing commitments and escalate (monitoring).
  • run_autonomous(...)  — let Gemini autonomously use the read toolbelt to answer
                           a free-form request ("Ask Kamal"), demonstrating live
                           multi-step function-calling.

The Orchestrator never performs side effects directly — those flow through the
Executor's approval gate.
"""

from __future__ import annotations

from app.agents import executor, planner, risk_monitor, watcher
from app.gemini.function_calling import run_tool_loop
from app.logging_config import get_logger
from app.models import Commitment, User
from app.store import get_store
from app.tools.toolbelt import build_read_toolbelt

log = get_logger("agent.orchestrator")

_ASSISTANT_SYSTEM = (
    "You are Kamal, an autonomous chief-of-staff. Use the available tools to gather "
    "real information (the user's inbox, calendar free/busy, risk scoring, and web "
    "lookups) before answering. Be concise, concrete, and proactive. When you reference "
    "the user's schedule or commitments, base it on tool results, not assumptions."
)


def _process_commitment(user: User, commitment: Commitment) -> dict:
    """Plan (if needed) → score → escalate a single commitment."""
    store = get_store()
    if store.get_plan_for_commitment(commitment.id) is None:
        planner.plan_commitment(user, commitment)
    risk = risk_monitor.assess(user, commitment)
    actions = executor.escalate(user, commitment, risk)
    return {
        "commitment_id": commitment.id,
        "title": commitment.title,
        "risk_score": risk.score,
        "risk_tier": risk.tier.value,
        "actions": [{"type": a.action_type.value, "title": a.title, "status": a.status.value} for a in actions],
    }


def run_full(user: User) -> dict:
    """Full autonomous cycle over the user's sources."""
    log.info("Orchestrator: FULL cycle for user %s", user.id)
    new_commitments = watcher.scan_inbox(user)

    store = get_store()
    results = [_process_commitment(user, c) for c in store.list_commitments(user.id)]
    summary = {
        "ingested": len(new_commitments),
        "processed": len(results),
        "by_tier": _tier_counts(results),
        "results": results,
    }
    log.info("Orchestrator: cycle done — %s", summary["by_tier"])
    return summary


def run_cycle(user: User) -> dict:
    """Re-score and escalate existing commitments without re-ingesting."""
    log.info("Orchestrator: monitoring cycle for user %s", user.id)
    store = get_store()
    results = [_process_commitment(user, c) for c in store.list_commitments(user.id)]
    return {"processed": len(results), "by_tier": _tier_counts(results), "results": results}


def run_autonomous(user: User, message: str) -> dict:
    """Let Gemini autonomously use the read toolbelt to answer a request."""
    log.info("Orchestrator: autonomous request for user %s: %s", user.id, message[:80])
    registry = build_read_toolbelt(user)
    result = run_tool_loop(
        user_message=message,
        registry=registry,
        tier="fast",
        system_instruction=_ASSISTANT_SYSTEM,
        max_steps=8,
    )
    return {
        "answer": result.text,
        "tool_calls": [{"tool": c.name, "args": c.args} for c in result.tool_calls],
        "steps": result.steps,
    }


def _tier_counts(results: list[dict]) -> dict:
    counts = {"green": 0, "amber": 0, "red": 0}
    for r in results:
        counts[r["risk_tier"]] = counts.get(r["risk_tier"], 0) + 1
    return counts
