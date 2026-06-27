"""Deterministic tests for the Risk Engine and Executor (no Gemini)."""

from datetime import timedelta

from app.agents import executor
from app.agents.risk_engine import compute_risk
from app.models import (
    Action,
    ActionStatus,
    ActionType,
    User,
    utcnow,
)
from app.store import get_store, reset_store


# ---- Risk engine ----
def test_low_risk_is_green():
    now = utcnow()
    c = compute_risk(
        now=now,
        hard_deadline=now + timedelta(days=6),
        effort_remaining_minutes=60,
        free_minutes_before_deadline=2000,
        max_stakeholder_importance=2,
    )
    assert c.tier == "green" and c.score < 40


def test_tight_deadline_overbooked_is_red():
    now = utcnow()
    c = compute_risk(
        now=now,
        hard_deadline=now + timedelta(hours=12),
        effort_remaining_minutes=300,
        free_minutes_before_deadline=60,
        max_stakeholder_importance=5,
        behavioral_factor=0.4,
    )
    assert c.tier == "red" and c.score >= 70


def test_past_due_with_work_is_red():
    now = utcnow()
    c = compute_risk(
        now=now,
        hard_deadline=now - timedelta(hours=2),
        effort_remaining_minutes=30,
        free_minutes_before_deadline=0,
    )
    assert c.tier == "red" and c.score >= 85


def test_factors_are_transparent():
    now = utcnow()
    c = compute_risk(
        now=now,
        hard_deadline=now + timedelta(hours=24),
        effort_remaining_minutes=120,
        free_minutes_before_deadline=120,
    )
    for key in ("effort_pressure", "deadline_proximity", "stakeholder_weight", "behavioral_factor", "weights", "inputs"):
        assert key in c.factors


# ---- Executor execution + approval gate ----
def _demo_user() -> User:
    reset_store()
    return get_store().save_user(User(email="x@example.com", is_demo=True))


def test_execute_nudge_is_noop_but_marked_done():
    user = _demo_user()
    action = get_store().save_action(Action(user_id=user.id, action_type=ActionType.NUDGE, payload={}))
    executor.execute_action(user, action)
    assert action.status == ActionStatus.EXECUTED


def test_execute_calendar_action_simulates_when_offline():
    user = _demo_user()
    action = get_store().save_action(
        Action(
            user_id=user.id,
            action_type=ActionType.DO,
            payload={
                "tool": "create_calendar_event",
                "args": {
                    "summary": "Focus",
                    "start": "2026-01-05T09:00:00+00:00",
                    "end": "2026-01-05T10:00:00+00:00",
                },
            },
        )
    )
    result = executor.execute_action(user, action)
    assert result.status == ActionStatus.EXECUTED
    assert result.result.get("simulated") is True


def test_decline_sets_declined_status():
    user = _demo_user()
    action = get_store().save_action(Action(user_id=user.id, action_type=ActionType.DO, payload={}))
    executor.decline(user, action.id)
    assert get_store().get_action(action.id).status == ActionStatus.DECLINED
