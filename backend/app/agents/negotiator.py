"""Negotiator Agent — damage control when a miss is unavoidable.

When a commitment is past due or genuinely cannot fit the available time, the
Negotiator drafts the graceful "I need a short extension / let's reschedule"
message to the right stakeholder and stages it for approval (it never sends
without the user's go-ahead). This makes damage control a first-class feature.

Contract:
  inputs : a User and a Commitment
  tools  : send_email_draft (staged), propose_reschedule
  output : an Action (type=extension or reschedule), staged for approval
"""

from __future__ import annotations

from app.gemini.client import gemini_available
from app.gemini.function_calling import generate_text
from app.logging_config import get_logger
from app.models import (
    Action,
    ActionStatus,
    ActionType,
    AgentName,
    Commitment,
    User,
    utcnow,
)
from app.store import get_store

log = get_logger("agent.negotiator")


def _recipient(commitment: Commitment):
    return next((s for s in commitment.stakeholders if s.email), None)


def draft_extension(user: User, commitment: Commitment) -> Action | None:
    """Draft an extension/reschedule request to the commitment's stakeholder."""
    recipient = _recipient(commitment)
    deadline = commitment.hard_deadline.isoformat() if commitment.hard_deadline else "the agreed time"

    body = ""
    if gemini_available():
        prompt = (
            f"Commitment: {commitment.title}\n"
            f"Recipient: {recipient.name if recipient else 'the stakeholder'}\n"
            f"Current deadline: {deadline}\n\n"
            "The user is at serious risk of missing this. Write a short, professional, "
            "non-grovelling email that (1) proactively flags the risk, (2) proposes a specific "
            "brief extension or a concrete alternative, and (3) reaffirms commitment to quality. "
            "Warm, concise, max ~120 words."
        )
        try:
            body = generate_text(
                prompt=prompt,
                tier="fast",
                system_instruction="You are Kamal's Negotiator: tactful, concise damage-control drafting.",
                temperature=0.5,
            ).strip()
        except Exception as exc:  # noqa: BLE001
            log.warning("extension draft failed: %s", exc)

    if not body:
        body = (
            f"Hi {recipient.name if recipient else 'there'},\n\n"
            f"Quick heads-up on '{commitment.title}': to keep the quality high I may need a short "
            "extension. Could we push to a slightly later time? Happy to share progress in the "
            "meantime.\n\nThanks for understanding."
        )

    to = recipient.email if recipient else ""
    subject = f"Quick note on: {commitment.title}"
    action = Action(
        user_id=user.id,
        commitment_id=commitment.id,
        agent=AgentName.NEGOTIATOR,
        action_type=ActionType.EXTENSION,
        tier=commitment.risk_tier,
        title="Draft extension request",
        summary=f"Proactively ask {recipient.name if recipient else 'the stakeholder'} for a short extension.",
        preview=f"To: {to or '(no email on file)'}\nSubject: {subject}\n\n{body}",
        status=ActionStatus.PROPOSED,
        payload={
            "do_kind": "extension",
            "tool": "send_email_draft" if to else None,
            "args": {"to": to, "subject": subject, "body": body} if to else {},
        },
    )
    get_store().save_action(action)
    log.info("Negotiator drafted extension for '%s'", commitment.title)
    return action
