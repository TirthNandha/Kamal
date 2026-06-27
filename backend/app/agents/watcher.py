"""Watcher Agent — extracts commitments from the user's sources.

Sources: Gmail (seeded or real), uploaded documents, and voice/manual text.
For each source it runs Gemini structured-output extraction (ExtractionResult),
filters out noise (newsletters, FYIs) via the ``is_commitment``/confidence
fields, maps results onto domain :class:`Commitment` objects, and persists them.

Contract:
  inputs : a User and a source (inbox scan, document text, or free text)
  tools  : scan_gmail, extract_from_document (used directly, deterministically)
  output : list[Commitment] (saved to the store)
"""

from __future__ import annotations

from datetime import datetime

from app.gemini.client import gemini_available
from app.gemini.function_calling import generate_json
from app.gemini.schemas import ExtractedCommitment, ExtractionResult
from app.logging_config import get_logger
from app.models import (
    Commitment,
    CommitmentSource,
    Stakeholder,
    User,
    utcnow,
)
from app.store import get_store
from app.tools.gmail_tools import scan_gmail

log = get_logger("agent.watcher")

_SYSTEM = (
    "You are the Watcher, the ingestion agent of Kamal, an autonomous chief-of-staff. "
    "Your job is to read raw content and extract genuine COMMITMENTS — things the user "
    "must personally do, usually with a deadline or an explicit ask from someone. "
    "Be precise: newsletters, marketing, FYIs, and social pleasantries are NOT commitments "
    "(set is_commitment=false for them). Resolve relative dates ('Thursday', 'in 2 days') "
    "to absolute ISO 8601 datetimes using the provided current time. Estimate effort honestly."
)


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt
    except ValueError:
        return None


def _to_commitment(user: User, ex: ExtractedCommitment, source: CommitmentSource) -> Commitment:
    return Commitment(
        user_id=user.id,
        title=ex.title.strip() or "Untitled commitment",
        description=ex.description.strip(),
        source=source,
        source_ref=ex.source_ref,
        hard_deadline=_parse_dt(ex.hard_deadline),
        soft_deadline=_parse_dt(ex.soft_deadline),
        estimated_effort_minutes=max(5, ex.estimated_effort_minutes),
        stakeholders=[
            Stakeholder(name=s.name, email=s.email, importance=s.importance) for s in ex.stakeholders
        ],
    )


def _extract(
    user: User,
    content: str,
    source: CommitmentSource,
    *,
    min_confidence: float = 0.45,
    fallback: ExtractionResult | None = None,
) -> list[Commitment]:
    result: ExtractionResult | None = None
    if gemini_available():
        prompt = (
            f"Current time (UTC): {utcnow().isoformat()}\n"
            f"User timezone: {user.timezone}\n\n"
            f"Extract all genuine commitments from the following {source.value} content. "
            f"Return every candidate with is_commitment set appropriately.\n\n"
            f"=== CONTENT ===\n{content}"
        )
        try:
            result = generate_json(
                prompt=prompt,
                response_schema=ExtractionResult,
                tier="fast",
                system_instruction=_SYSTEM,
            )
        except Exception as exc:  # noqa: BLE001 - rate limit / quota / transient
            log.warning("Watcher extraction via Gemini failed: %s", exc)

    if result is None:
        if fallback is not None:
            log.info("Watcher using canned demo extraction (Gemini unavailable).")
            result = fallback
        else:
            return []

    store = get_store()
    # Dedupe against commitments already ingested from the same source item.
    existing_refs = {c.source_ref for c in store.list_commitments(user.id) if c.source_ref}
    saved: list[Commitment] = []
    for ex in result.commitments:
        if not ex.is_commitment or ex.confidence < min_confidence:
            continue
        if ex.source_ref and ex.source_ref in existing_refs:
            continue
        commitment = _to_commitment(user, ex, source)
        store.save_commitment(commitment)
        existing_refs.add(ex.source_ref)
        saved.append(commitment)
    log.info(
        "Watcher extracted %d commitment(s) from %s (of %d candidates)",
        len(saved),
        source.value,
        len(result.commitments),
    )
    return saved


def scan_inbox(user: User, max_results: int = 10) -> list[Commitment]:
    """Scan the user's inbox (seeded or real) and extract commitments."""
    messages = scan_gmail(user, max_results=max_results)
    # Render the inbox into a single block, tagging each message with its id so
    # Gemini can return an accurate source_ref.
    blocks = []
    for m in messages:
        blocks.append(
            f"[email id={m['id']}] From: {m['from']} <{m.get('from_email','')}> | "
            f"Date: {m.get('date','')}\nSubject: {m['subject']}\n{m['body']}"
        )
    content = "\n\n---\n\n".join(blocks)
    # For the demo user, fall back to canned commitments if Gemini is unavailable
    # (e.g. free-tier daily quota exhausted) so the killer demo always populates.
    fallback = None
    if user.is_demo:
        from app.demo.canned import canned_extraction

        fallback = canned_extraction()
    return _extract(user, content, CommitmentSource.GMAIL, fallback=fallback)


def from_text(user: User, text: str, source: CommitmentSource = CommitmentSource.MANUAL) -> list[Commitment]:
    """Extract commitments from free text (manual capture, voice transcript, doc text)."""
    return _extract(user, text, source)
