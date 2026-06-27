"""Seeded demo data for the killer demo.

Provides a demo user, a realistic Gmail inbox (with one commitment *buried* in an
email the user never logged), and a busy calendar — so the full
Watcher → Planner → Risk → Executor flow runs reliably during judging without any
live Google account. All dates are computed relative to "now" so the demo is
always live and the deadlines stay tight.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from app.models import User

DEMO_USER_ID = "demo-user"
DEMO_USER_EMAIL = "demo@kamal.app"
DEMO_TZ = "Asia/Kolkata"


def get_demo_user() -> User:
    """A stable demo user (fixed id) with sensible working hours + approval rules."""
    return User(
        id=DEMO_USER_ID,
        email=DEMO_USER_EMAIL,
        name="Demo Founder",
        timezone=DEMO_TZ,
        work_start_hour=9,
        work_end_hour=18,
        is_demo=True,
    )


def _local(now_local: datetime, day_offset: int, hour: int, minute: int = 0) -> datetime:
    """Build a tz-aware datetime at a given day offset + time in the demo timezone."""
    base = (now_local + timedelta(days=day_offset)).replace(
        hour=hour, minute=minute, second=0, microsecond=0
    )
    return base


def demo_gmail_messages(now_utc: datetime | None = None) -> list[dict]:
    """Seeded inbox. Message #1 hides the killer-demo commitment.

    Returns dicts shaped like the normalized output of the scan_gmail tool.
    """
    tz = ZoneInfo(DEMO_TZ)
    now_local = (now_utc or datetime.now(tz)).astimezone(tz)

    tomorrow = now_local + timedelta(days=1)
    in_two_days = now_local + timedelta(days=2)

    return [
        {
            # 🎯 The buried commitment — never logged anywhere, and now urgent.
            "id": "msg_investor_followup",
            "from": "Priya Nair",
            "from_email": "priya@elevate.vc",
            "subject": "Timeline moved up — materials by tomorrow EOD?",
            "date": (now_local - timedelta(hours=6)).isoformat(),
            "body": (
                "Hi,\n\nReally enjoyed our conversation — the team is excited about what you're "
                "building. Quick but important update: our investment committee got pulled forward, "
                "so I now need your materials by END OF DAY TOMORROW (6pm) to circulate to the "
                "partners before the meeting:\n\n"
                "  1. Your updated financial model (3-year projection), and\n"
                "  2. A one-page traction summary (MRR, growth rate, key logos).\n\n"
                "I know it's tight — this is a hard cutoff on our side. Really looking forward to "
                "championing this internally. Thank you!\n\nBest,\nPriya\nElevate Ventures"
            ),
            # High-importance stakeholder, ~1 day out, ~4h of work → Red tier.
            "deadline_hint": tomorrow.replace(hour=18, minute=0).isoformat(),
        },
        {
            "id": "msg_pr_review",
            "from": "Arjun (Eng)",
            "from_email": "arjun@yourstartup.com",
            "subject": "Review the billing refactor PR #482 (it's a big one)",
            "date": (now_local - timedelta(hours=3)).isoformat(),
            "body": (
                "Hey, I opened PR #482 for the billing refactor — it's a sizeable change touching "
                "invoicing and proration. Could you give it a thorough review within the next two "
                "days so we can merge and unblock QA? Probably a couple of hours of careful review. "
                "Thanks!"
            ),
            "deadline_hint": in_two_days.replace(hour=17, minute=0).isoformat(),
        },
        {
            "id": "msg_invoice",
            "from": "AWS Billing",
            "from_email": "no-reply@aws.amazon.com",
            "subject": "Your invoice is due in 2 days",
            "date": (now_local - timedelta(hours=30)).isoformat(),
            "body": (
                "Your AWS invoice of $842.10 for the previous billing period is due in 2 days. "
                "Please ensure your payment method is up to date to avoid service interruption."
            ),
            "deadline_hint": (now_local + timedelta(days=2)).replace(hour=18, minute=0).isoformat(),
        },
        {
            # Pure noise — the Watcher should NOT create a commitment from this.
            "id": "msg_newsletter",
            "from": "Lenny's Newsletter",
            "from_email": "newsletter@lenny.com",
            "subject": "How the best PMs run discovery",
            "date": (now_local - timedelta(hours=8)).isoformat(),
            "body": "This week: a deep dive on continuous product discovery. Read online ›",
            "deadline_hint": None,
        },
        {
            # Soft/social — low urgency, optional commitment.
            "id": "msg_coffee",
            "from": "Sara Lin",
            "from_email": "sara@designco.com",
            "subject": "Coffee next week?",
            "date": (now_local - timedelta(hours=50)).isoformat(),
            "body": "Would love to catch up — are you free for coffee sometime next week? No rush.",
            "deadline_hint": None,
        },
    ]


def demo_calendar_events(now_utc: datetime | None = None) -> list[dict]:
    """A busy calendar over the next few days, so free time is genuinely scarce.

    This is what makes the investor deliverable land in the Red tier: ~5h of work
    but very little free time before Thursday.
    """
    tz = ZoneInfo(DEMO_TZ)
    now_local = (now_utc or datetime.now(tz)).astimezone(tz)

    events: list[dict] = []

    def add(day: int, start_h: int, end_h: int, summary: str) -> None:
        events.append(
            {
                "id": f"evt_{day}_{start_h}",
                "summary": summary,
                "start": _local(now_local, day, start_h).isoformat(),
                "end": _local(now_local, day, end_h).isoformat(),
            }
        )

    # Today + next 3 days packed with meetings during working hours (9–18).
    add(0, 10, 11, "Standup")
    add(0, 11, 13, "Customer onboarding call")
    add(0, 14, 16, "Product sync")
    add(0, 16, 17, "1:1 with Arjun")
    add(1, 9, 10, "Standup")
    add(1, 10, 12, "Sales demo — Acme")
    add(1, 13, 15, "Hiring panel")
    add(1, 15, 18, "Roadmap workshop")
    add(2, 9, 11, "Investor prep call")
    add(2, 11, 13, "Design review")
    add(2, 14, 17, "Offsite planning")
    add(3, 9, 12, "All-hands")
    add(3, 13, 16, "Board deck review")

    return events
