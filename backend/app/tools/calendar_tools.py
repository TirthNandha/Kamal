"""Calendar tools: free/busy lookup and event creation.

Works on seeded demo data when the user has no Google connection, and on the
real Google Calendar API when connected — same return shape either way, so
agents are agnostic to the source.

Google API: Google Calendar.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from app.demo.seed_data import demo_calendar_events
from app.google.services import calendar_service
from app.logging_config import get_logger
from app.models import User, utcnow
from app.util.timeslots import Interval, compute_free_slots, total_free_minutes

log = get_logger("tools.calendar")


def _demo_busy(now: datetime) -> list[tuple[datetime, datetime]]:
    out = []
    for evt in demo_calendar_events(now):
        out.append((datetime.fromisoformat(evt["start"]), datetime.fromisoformat(evt["end"])))
    return out


def _real_busy(service, now: datetime, days_ahead: int) -> list[tuple[datetime, datetime]]:
    body = {
        "timeMin": now.isoformat(),
        "timeMax": (now + timedelta(days=days_ahead + 1)).isoformat(),
        "items": [{"id": "primary"}],
    }
    resp = service.freebusy().query(body=body).execute()
    busy = resp.get("calendars", {}).get("primary", {}).get("busy", [])
    return [(datetime.fromisoformat(b["start"]), datetime.fromisoformat(b["end"])) for b in busy]


def read_calendar_freebusy(user: User, days_ahead: int = 5) -> dict:
    """Return busy intervals and open working-hour slots over the horizon.

    Returns:
        {"busy": [...], "free_slots": [{start, end, minutes}], "total_free_minutes": int}
    """
    now = utcnow()
    service = calendar_service(user.id)
    if service is not None:
        busy = _real_busy(service, now, days_ahead)
        source = "google"
    else:
        busy = _demo_busy(now)
        source = "demo"

    slots = compute_free_slots(
        busy,
        tz=user.timezone,
        work_start_hour=user.work_start_hour,
        work_end_hour=user.work_end_hour,
        now=now,
        horizon_days=days_ahead,
    )
    log.info("freebusy[%s] user=%s busy=%d free_slots=%d", source, user.id, len(busy), len(slots))
    return {
        "source": source,
        "busy": [{"start": s.isoformat(), "end": e.isoformat()} for s, e in busy],
        "free_slots": [
            {"start": s.start.isoformat(), "end": s.end.isoformat(), "minutes": s.minutes}
            for s in slots
        ],
        "total_free_minutes": total_free_minutes(slots),
    }


def free_intervals(user: User, days_ahead: int = 7) -> list[Interval]:
    """Convenience for the Planner: open slots as Interval objects."""
    now = utcnow()
    service = calendar_service(user.id)
    busy = _real_busy(service, now, days_ahead) if service else _demo_busy(now)
    return compute_free_slots(
        busy,
        tz=user.timezone,
        work_start_hour=user.work_start_hour,
        work_end_hour=user.work_end_hour,
        now=now,
        horizon_days=days_ahead,
    )


def create_calendar_event(
    user: User, *, summary: str, start: str, end: str, description: str = ""
) -> dict:
    """Create a real calendar event (side-effectful; gated by the Executor).

    In demo mode (no Google connection) this returns a simulated event so the
    flow stays end-to-end without writing to anyone's calendar.
    """
    service = calendar_service(user.id)
    if service is None:
        log.info("create_calendar_event[demo] %s (%s → %s)", summary, start, end)
        return {
            "simulated": True,
            "id": f"demo-evt-{abs(hash((summary, start))) % 100000}",
            "summary": summary,
            "start": start,
            "end": end,
            "htmlLink": "https://calendar.google.com/(demo)",
        }
    event = {
        "summary": summary,
        "description": description,
        "start": {"dateTime": start},
        "end": {"dateTime": end},
    }
    created = service.events().insert(calendarId="primary", body=event).execute()
    log.info("create_calendar_event[google] %s -> %s", summary, created.get("id"))
    return {
        "simulated": False,
        "id": created.get("id"),
        "summary": summary,
        "start": start,
        "end": end,
        "htmlLink": created.get("htmlLink"),
    }
