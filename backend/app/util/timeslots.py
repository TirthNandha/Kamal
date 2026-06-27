"""Free/busy time-slot math (timezone-aware).

Given a set of busy intervals and a user's working hours, compute the open
work slots between now and a horizon. Used by the calendar tool (to report
availability) and the Planner (to place work blocks). Pure functions — no I/O —
so they're easy to test and reason about.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo


@dataclass
class Interval:
    """A half-open time interval [start, end) (tz-aware)."""

    start: datetime
    end: datetime

    @property
    def minutes(self) -> int:
        return max(0, int((self.end - self.start).total_seconds() // 60))


def _merge(intervals: list[Interval]) -> list[Interval]:
    """Merge overlapping/adjacent intervals."""
    if not intervals:
        return []
    ordered = sorted(intervals, key=lambda i: i.start)
    merged = [Interval(ordered[0].start, ordered[0].end)]
    for cur in ordered[1:]:
        last = merged[-1]
        if cur.start <= last.end:
            last.end = max(last.end, cur.end)
        else:
            merged.append(Interval(cur.start, cur.end))
    return merged


def compute_free_slots(
    busy: list[tuple[datetime, datetime]],
    *,
    tz: str,
    work_start_hour: int,
    work_end_hour: int,
    now: datetime,
    horizon_days: int = 5,
    min_slot_minutes: int = 30,
) -> list[Interval]:
    """Return open working-hour slots between ``now`` and ``now + horizon_days``.

    Args:
        busy: list of (start, end) tz-aware busy intervals.
        tz: IANA timezone name for the user's working hours.
        work_start_hour / work_end_hour: daily working window (local time).
        now: tz-aware "current time"; slots before it are excluded.
        horizon_days: how many days ahead to consider.
        min_slot_minutes: ignore gaps shorter than this.
    """
    zone = ZoneInfo(tz)
    now_local = now.astimezone(zone)
    busy_merged = _merge([Interval(s.astimezone(zone), e.astimezone(zone)) for s, e in busy])

    free: list[Interval] = []
    for day in range(horizon_days + 1):
        day_date = (now_local + timedelta(days=day)).date()
        window_start = datetime.combine(
            day_date, datetime.min.time(), tzinfo=zone
        ).replace(hour=work_start_hour)
        window_end = window_start.replace(hour=work_end_hour)
        # Clamp the first day's window to the future.
        window_start = max(window_start, now_local)
        if window_start >= window_end:
            continue

        # Subtract busy intervals overlapping this window.
        cursor = window_start
        for b in busy_merged:
            if b.end <= cursor or b.start >= window_end:
                continue
            if b.start > cursor:
                gap = Interval(cursor, min(b.start, window_end))
                if gap.minutes >= min_slot_minutes:
                    free.append(gap)
            cursor = max(cursor, b.end)
            if cursor >= window_end:
                break
        if cursor < window_end:
            tail = Interval(cursor, window_end)
            if tail.minutes >= min_slot_minutes:
                free.append(tail)

    return free


def total_free_minutes(slots: list[Interval]) -> int:
    return sum(s.minutes for s in slots)
