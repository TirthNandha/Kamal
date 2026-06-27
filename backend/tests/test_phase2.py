"""Deterministic tests for Phase 2 scheduling/extraction internals (no Gemini)."""

from datetime import datetime
from zoneinfo import ZoneInfo

from app.agents.planner import _SlotPool, _topo_order
from app.agents.watcher import _parse_dt
from app.gemini.schemas import PlannedSubtask
from app.util.timeslots import Interval, compute_free_slots, total_free_minutes

UTC = ZoneInfo("UTC")


# ---- free/busy math ----
def test_free_slots_full_day_when_no_busy():
    now = datetime(2026, 1, 5, 8, 0, tzinfo=UTC)  # before the work window
    slots = compute_free_slots([], tz="UTC", work_start_hour=9, work_end_hour=17, now=now, horizon_days=0)
    assert len(slots) == 1 and slots[0].minutes == 480


def test_free_slots_split_around_busy():
    now = datetime(2026, 1, 5, 8, 0, tzinfo=UTC)
    busy = [(datetime(2026, 1, 5, 11, tzinfo=UTC), datetime(2026, 1, 5, 12, tzinfo=UTC))]
    slots = compute_free_slots(busy, tz="UTC", work_start_hour=9, work_end_hour=17, now=now, horizon_days=0)
    assert len(slots) == 2
    assert total_free_minutes(slots) == 420  # 480 - 60


def test_free_slots_excludes_the_past():
    now = datetime(2026, 1, 5, 14, 0, tzinfo=UTC)  # 2pm
    slots = compute_free_slots([], tz="UTC", work_start_hour=9, work_end_hour=17, now=now, horizon_days=0)
    assert total_free_minutes(slots) == 180  # only 14:00–17:00 remains


# ---- slot pool allocation ----
def test_slotpool_allocates_earliest_first():
    slots = [Interval(datetime(2026, 1, 5, 9, tzinfo=UTC), datetime(2026, 1, 5, 12, tzinfo=UTC))]
    pool = _SlotPool(slots)
    first = pool.allocate(datetime(2026, 1, 5, 8, tzinfo=UTC), 60)
    assert first == (datetime(2026, 1, 5, 9, tzinfo=UTC), datetime(2026, 1, 5, 10, tzinfo=UTC))
    second = pool.allocate(datetime(2026, 1, 5, 8, tzinfo=UTC), 60)
    assert second[0] == datetime(2026, 1, 5, 10, tzinfo=UTC)


def test_slotpool_respects_earliest_start():
    slots = [Interval(datetime(2026, 1, 5, 9, tzinfo=UTC), datetime(2026, 1, 5, 17, tzinfo=UTC))]
    pool = _SlotPool(slots)
    block = pool.allocate(datetime(2026, 1, 5, 13, tzinfo=UTC), 30)
    assert block[0] == datetime(2026, 1, 5, 13, tzinfo=UTC)


# ---- dependency ordering ----
def test_topo_order_respects_dependencies():
    subs = [PlannedSubtask(title="b", depends_on=[1]), PlannedSubtask(title="a", depends_on=[])]
    order = _topo_order(subs)
    assert order.index(1) < order.index(0)


def test_topo_order_falls_back_on_cycle():
    subs = [PlannedSubtask(title="x", depends_on=[1]), PlannedSubtask(title="y", depends_on=[0])]
    assert _topo_order(subs) == [0, 1]


# ---- date parsing ----
def test_parse_dt():
    assert _parse_dt(None) is None
    assert _parse_dt("nonsense") is None
    assert _parse_dt("2026-07-03T17:00:00+00:00") is not None
    assert _parse_dt("2026-07-03T17:00:00Z") is not None
