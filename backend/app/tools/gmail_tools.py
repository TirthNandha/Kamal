"""Gmail tools: scan recent threads, and send a drafted email.

Demo mode (no Google connection) returns the seeded inbox; connected users hit
the real Gmail API. ``send_email_draft`` is side-effectful and is gated through
the Approvals tray by the Executor.

Google API: Gmail.
"""

from __future__ import annotations

import base64
from email.mime.text import MIMEText

from app.demo.seed_data import demo_gmail_messages
from app.google.services import gmail_service
from app.logging_config import get_logger
from app.models import User

log = get_logger("tools.gmail")


def _header(headers: list[dict], name: str) -> str:
    for h in headers:
        if h.get("name", "").lower() == name.lower():
            return h.get("value", "")
    return ""


def _extract_body(payload: dict) -> str:
    """Walk a Gmail message payload and return the best-effort plain-text body."""
    if payload.get("mimeType") == "text/plain":
        data = payload.get("body", {}).get("data")
        if data:
            return base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
    for part in payload.get("parts", []) or []:
        text = _extract_body(part)
        if text:
            return text
    # Fallback to any body data present.
    data = payload.get("body", {}).get("data")
    return base64.urlsafe_b64decode(data).decode("utf-8", errors="replace") if data else ""


def _scan_real(service, max_results: int) -> list[dict]:
    listing = (
        service.users()
        .messages()
        .list(userId="me", maxResults=max_results, q="newer_than:14d -category:promotions")
        .execute()
    )
    out: list[dict] = []
    for ref in listing.get("messages", []):
        msg = service.users().messages().get(userId="me", id=ref["id"], format="full").execute()
        headers = msg.get("payload", {}).get("headers", [])
        sender = _header(headers, "From")
        out.append(
            {
                "id": msg["id"],
                "from": sender.split("<")[0].strip(' "'),
                "from_email": sender.split("<")[-1].strip("<> ") if "<" in sender else sender,
                "subject": _header(headers, "Subject"),
                "date": _header(headers, "Date"),
                "body": (_extract_body(msg.get("payload", {})) or msg.get("snippet", ""))[:4000],
            }
        )
    return out


def scan_gmail(user: User, max_results: int = 10) -> list[dict]:
    """Return recent inbox messages (normalized). Demo seed if not connected."""
    service = gmail_service(user.id)
    if service is None:
        msgs = demo_gmail_messages()[:max_results]
        log.info("scan_gmail[demo] user=%s -> %d messages", user.id, len(msgs))
        return msgs
    msgs = _scan_real(service, max_results)
    log.info("scan_gmail[google] user=%s -> %d messages", user.id, len(msgs))
    return msgs


def send_email_draft(
    user: User, *, to: str, subject: str, body: str
) -> dict:
    """Send an email (side-effectful; gated by the Executor).

    In demo mode this simulates the send so the flow is end-to-end without
    emailing anyone.
    """
    service = gmail_service(user.id)
    if service is None:
        log.info("send_email_draft[demo] to=%s subject=%s", to, subject)
        return {"simulated": True, "to": to, "subject": subject, "status": "would_send"}

    message = MIMEText(body)
    message["to"] = to
    message["subject"] = subject
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
    sent = service.users().messages().send(userId="me", body={"raw": raw}).execute()
    log.info("send_email_draft[google] to=%s id=%s", to, sent.get("id"))
    return {"simulated": False, "to": to, "subject": subject, "id": sent.get("id"), "status": "sent"}
