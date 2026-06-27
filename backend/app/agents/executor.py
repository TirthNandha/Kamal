"""Executor Agent — the escalating action ladder.

Autonomy rises with risk:
  • Green            → no action.
  • Amber (rising)   → NUDGE (auto, context-aware) + DRAFT the real deliverable
                       (staged in the Approvals tray for one-click use).
  • Red (danger)     → DO: book a focus block on the calendar and/or stage the
                       send of the prepared deliverable — each passing through the
                       approval gate unless the user pre-authorized that action type.

Side-effectful actions are never fired blindly: they are saved as ``proposed``
Actions and only executed on approval (or if the user's approval_rules mark that
action type AUTO). ``execute_action`` performs the real tool call on approval.

Contract:
  inputs : a User, a Commitment, its latest RiskScore
  tools  : send_email_draft, create_calendar_event, create_task, save_to_drive
  output : list[Action] created (the autonomy audit trail)
"""

from __future__ import annotations

from datetime import timedelta

from app.gemini.client import gemini_available
from app.gemini.function_calling import generate_text
from app.logging_config import get_logger
from app.models import (
    Action,
    ActionStatus,
    ActionType,
    AgentName,
    ApprovalMode,
    Commitment,
    RiskScore,
    RiskTier,
    User,
    utcnow,
)
from app.store import get_store
from app.tools.calendar_tools import create_calendar_event, free_intervals
from app.tools.gmail_tools import send_email_draft
from app.tools.tasks_tools import create_task

log = get_logger("agent.executor")


# --------------------------------------------------------------------------- #
# Approval + execution
# --------------------------------------------------------------------------- #
def _approval_mode(user: User, action_type: ActionType) -> ApprovalMode:
    raw = user.approval_rules.get(action_type.value, ApprovalMode.ASK)
    return ApprovalMode(raw) if not isinstance(raw, ApprovalMode) else raw


def execute_action(user: User, action: Action) -> Action:
    """Run the real side effect behind an action and mark it executed."""
    tool = action.payload.get("tool")
    args = action.payload.get("args", {})
    if tool == "send_email_draft":
        result = send_email_draft(user, **args)
    elif tool == "create_calendar_event":
        result = create_calendar_event(user, **args)
    elif tool == "create_task":
        result = create_task(user, **args)
    else:
        result = {"noop": True}  # nudge/draft carry no external side effect
    action.status = ActionStatus.EXECUTED
    action.result = result
    action.decided_at = utcnow()
    get_store().save_action(action)
    log.info("Executed action %s (%s) -> %s", action.id, action.action_type.value, tool or "noop")
    return action


def _stage(user: User, action: Action, *, auto: bool) -> Action:
    """Persist an action; execute immediately if auto-approved, else leave proposed."""
    get_store().save_action(action)
    if auto:
        return execute_action(user, action)
    action.status = ActionStatus.PROPOSED
    get_store().save_action(action)
    return action


def _existing(commitment_id: str, user_id: str, action_type: ActionType, do_kind: str | None = None) -> Action | None:
    """Find an existing non-declined action of a type (to keep re-runs idempotent)."""
    for a in get_store().list_actions(user_id):
        if (
            a.commitment_id == commitment_id
            and a.action_type == action_type
            and a.status != ActionStatus.DECLINED
            and (do_kind is None or a.payload.get("do_kind") == do_kind)
        ):
            return a
    return None


# --------------------------------------------------------------------------- #
# Content generation
# --------------------------------------------------------------------------- #
def _make_nudge(user: User, commitment: Commitment, risk: RiskScore) -> Action:
    msg = ""
    if gemini_available():
        f = risk.factors.get("inputs", {})
        prompt = (
            f"Commitment '{commitment.title}' is at miss-risk {risk.score}/100 ({risk.tier.value}). "
            f"About {f.get('free_minutes_before_deadline')} min free before the deadline and "
            f"{f.get('effort_remaining_minutes')} min of work remaining. "
            "Write ONE punchy, supportive nudge (second person, max 24 words). No preamble."
        )
        try:
            msg = generate_text(prompt=prompt, tier="fast", temperature=0.5).strip()
        except Exception as exc:  # noqa: BLE001
            log.warning("nudge gen failed: %s", exc)
    if not msg:
        msg = f"Heads up — '{commitment.title}' is trending toward a miss. Let's get ahead of it."
    return Action(
        user_id=user.id,
        commitment_id=commitment.id,
        agent=AgentName.EXECUTOR,
        action_type=ActionType.NUDGE,
        tier=risk.tier,
        title="Nudge",
        summary=msg,
        preview=msg,
        payload={},
    )


def _make_draft(user: User, commitment: Commitment, risk: RiskScore) -> Action:
    body = ""
    if gemini_available():
        deadline = commitment.hard_deadline.isoformat() if commitment.hard_deadline else "soon"
        prompt = (
            f"Commitment: {commitment.title}\n"
            f"Details: {commitment.description or '(none)'}\n"
            f"Deadline: {deadline}\n\n"
            "Write a NEAR-COMPLETE first draft of the actual deliverable for this commitment. "
            "If it's an email or message, write the full email. If it's a document (summary, "
            "report section, plan), write the document itself. Be specific and immediately usable; "
            "only use bracketed placeholders like [MRR] where real private data is truly required."
        )
        system = (
            "You are the Executor's drafting function for Kamal, an autonomous chief-of-staff. "
            "Produce real, near-finished deliverables a busy founder could send or submit with "
            "minimal edits — not outlines or advice."
        )
        try:
            body = generate_text(prompt=prompt, tier="pro", system_instruction=system, temperature=0.6).strip()
        except Exception as exc:  # noqa: BLE001
            log.warning("draft gen (pro) failed, retrying fast: %s", exc)
            try:
                body = generate_text(prompt=prompt, tier="fast", system_instruction=system).strip()
            except Exception as exc2:  # noqa: BLE001
                log.warning("draft gen (fast) failed: %s", exc2)
                body = ""
    if not body:
        # Canned deliverable draft for the demo, so the wow-moment always lands.
        from app.demo.canned import canned_draft

        body = canned_draft(commitment.source_ref) or (
            f"Deliverable for: {commitment.title}\n\n(Live draft generation is "
            "temporarily unavailable — connect Gemini quota to regenerate.)"
        )
    return Action(
        user_id=user.id,
        commitment_id=commitment.id,
        agent=AgentName.EXECUTOR,
        action_type=ActionType.DRAFT,
        tier=risk.tier,
        title=f"Draft ready: {commitment.title}",
        summary="A near-complete first draft is ready for your review.",
        preview=body,
        payload={"draft_body": body},
    )


def _focus_block_action(user: User, commitment: Commitment, risk: RiskScore) -> Action | None:
    """A DO action that books a focused work block for the most critical subtask."""
    plan = get_store().get_plan_for_commitment(commitment.id)
    subtask = None
    if plan and plan.subtasks:
        pending = [s for s in plan.subtasks if not s.done]
        subtask = max(pending, key=lambda s: s.effort_minutes) if pending else None

    if subtask and subtask.scheduled_start and subtask.scheduled_end:
        start, end = subtask.scheduled_start, subtask.scheduled_end
        label = subtask.title
    else:
        slots = free_intervals(user, days_ahead=7)
        if not slots:
            return None
        start = slots[0].start
        minutes = min(90, slots[0].minutes)
        end = start + timedelta(minutes=minutes)
        label = commitment.title

    return Action(
        user_id=user.id,
        commitment_id=commitment.id,
        agent=AgentName.EXECUTOR,
        action_type=ActionType.DO,
        tier=risk.tier,
        title="Book focus block",
        summary=f"Reserve {label} on your calendar.",
        preview=f"📅 {label}\n{start.isoformat()} → {end.isoformat()}",
        payload={
            "do_kind": "focus_block",
            "tool": "create_calendar_event",
            "args": {
                "summary": f"Focus: {label}",
                "start": start.isoformat(),
                "end": end.isoformat(),
                "description": f"Kamal-reserved focus block for: {commitment.title}",
            },
        },
    )


def _send_deliverable_action(user: User, commitment: Commitment, risk: RiskScore, draft_body: str) -> Action | None:
    """A DO action that stages sending the prepared deliverable to the stakeholder."""
    recipient = next((s for s in commitment.stakeholders if s.email), None)
    if not recipient:
        return None
    subject = commitment.title
    return Action(
        user_id=user.id,
        commitment_id=commitment.id,
        agent=AgentName.EXECUTOR,
        action_type=ActionType.DO,
        tier=risk.tier,
        title=f"Send to {recipient.name or recipient.email}",
        summary=f"Send the prepared deliverable to {recipient.email}.",
        preview=f"To: {recipient.email}\nSubject: {subject}\n\n{draft_body}",
        payload={
            "do_kind": "send_deliverable",
            "tool": "send_email_draft",
            "args": {"to": recipient.email, "subject": subject, "body": draft_body},
        },
    )


# --------------------------------------------------------------------------- #
# Escalation entrypoint
# --------------------------------------------------------------------------- #
def escalate(user: User, commitment: Commitment, risk: RiskScore) -> list[Action]:
    """Create the appropriate actions for the commitment's current risk tier."""
    if risk.tier == RiskTier.GREEN:
        return []

    created: list[Action] = []

    # NUDGE — auto (no side effect).
    if _existing(commitment.id, user.id, ActionType.NUDGE) is None:
        created.append(_stage(user, _make_nudge(user, commitment, risk), auto=True))

    # DRAFT — staged for review (Amber and Red).
    draft = _existing(commitment.id, user.id, ActionType.DRAFT)
    if draft is None:
        draft = _make_draft(user, commitment, risk)
        _stage(user, draft, auto=False)
        created.append(draft)
    draft_body = draft.payload.get("draft_body", "")

    # DO — only at Red (danger).
    if risk.tier == RiskTier.RED:
        do_auto = _approval_mode(user, ActionType.DO) == ApprovalMode.AUTO
        if _existing(commitment.id, user.id, ActionType.DO, do_kind="focus_block") is None:
            block = _focus_block_action(user, commitment, risk)
            if block is not None:
                created.append(_stage(user, block, auto=do_auto))
        if _existing(commitment.id, user.id, ActionType.DO, do_kind="send_deliverable") is None:
            send = _send_deliverable_action(user, commitment, risk, draft_body)
            if send is not None:
                # External sends always require explicit approval, regardless of rules.
                created.append(_stage(user, send, auto=False))

    log.info("Executor escalated '%s' (%s): %d action(s)", commitment.title, risk.tier.value, len(created))
    return created


def approve(user: User, action_id: str) -> Action | None:
    """Approve and execute a proposed action."""
    store = get_store()
    action = store.get_action(action_id)
    if action is None or action.user_id != user.id:
        return None
    if action.status in (ActionStatus.PROPOSED, ActionStatus.APPROVED):
        return execute_action(user, action)
    return action


def decline(user: User, action_id: str) -> Action | None:
    """Decline a proposed action."""
    store = get_store()
    action = store.get_action(action_id)
    if action is None or action.user_id != user.id:
        return None
    action.status = ActionStatus.DECLINED
    action.decided_at = utcnow()
    store.save_action(action)
    return action
