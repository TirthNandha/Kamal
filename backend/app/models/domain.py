"""Core domain models (pydantic v2).

These are the canonical shapes that flow between agents and into the store.
Datetimes are timezone-aware UTC. IDs are short uuid4 hex strings.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, Field


def new_id() -> str:
    """Return a short, unique id (uuid4 hex)."""
    return uuid.uuid4().hex


def utcnow() -> datetime:
    """Return the current timezone-aware UTC time."""
    return datetime.now(timezone.utc)


# --------------------------------------------------------------------------- #
# Enums
# --------------------------------------------------------------------------- #
class CommitmentSource(str, Enum):
    GMAIL = "gmail"
    CALENDAR = "calendar"
    DOCUMENT = "document"
    VOICE = "voice"
    MANUAL = "manual"


class CommitmentStatus(str, Enum):
    ACTIVE = "active"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    MISSED = "missed"
    ARCHIVED = "archived"


class RiskTier(str, Enum):
    GREEN = "green"
    AMBER = "amber"
    RED = "red"


class AgentName(str, Enum):
    ORCHESTRATOR = "orchestrator"
    WATCHER = "watcher"
    PLANNER = "planner"
    RISK_MONITOR = "risk_monitor"
    EXECUTOR = "executor"
    NEGOTIATOR = "negotiator"


class ActionType(str, Enum):
    NUDGE = "nudge"          # gentle, context-aware prompt to the user
    DRAFT = "draft"          # generate the actual deliverable first draft
    DO = "do"                # execute a side-effectful action (send, create, file)
    RESCHEDULE = "reschedule"
    EXTENSION = "extension"  # draft an "I need more time" message


class ActionStatus(str, Enum):
    PROPOSED = "proposed"    # staged, awaiting approval
    APPROVED = "approved"    # approved but not yet executed
    EXECUTED = "executed"    # side effect carried out
    DECLINED = "declined"
    FAILED = "failed"


class ApprovalMode(str, Enum):
    AUTO = "auto"  # execute without asking (standing authorization)
    ASK = "ask"    # require one-click human approval


# --------------------------------------------------------------------------- #
# Models
# --------------------------------------------------------------------------- #
class Stakeholder(BaseModel):
    """A person who cares about a commitment (e.g. a professor, manager, client)."""

    name: str = ""
    email: str = ""
    role: str = ""
    importance: int = Field(default=3, ge=1, le=5)  # 1=low, 5=critical


class Subtask(BaseModel):
    """A single, schedulable unit of work within a plan."""

    id: str = Field(default_factory=new_id)
    title: str
    effort_minutes: int = 30
    dependencies: list[str] = Field(default_factory=list)  # ids of prerequisite subtasks
    scheduled_start: datetime | None = None
    scheduled_end: datetime | None = None
    calendar_event_id: str | None = None
    done: bool = False


class Commitment(BaseModel):
    """A normalized obligation extracted from any source."""

    id: str = Field(default_factory=new_id)
    user_id: str
    title: str
    description: str = ""
    source: CommitmentSource = CommitmentSource.MANUAL
    source_ref: str = ""  # e.g. gmail message id, calendar event id, file name
    hard_deadline: datetime | None = None
    soft_deadline: datetime | None = None
    estimated_effort_minutes: int = 60
    stakeholders: list[Stakeholder] = Field(default_factory=list)
    status: CommitmentStatus = CommitmentStatus.ACTIVE
    current_risk_score: float | None = None
    risk_tier: RiskTier | None = None
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class Plan(BaseModel):
    """An ordered, time-boxed decomposition of a commitment into subtasks."""

    id: str = Field(default_factory=new_id)
    commitment_id: str
    user_id: str
    subtasks: list[Subtask] = Field(default_factory=list)
    version: int = 1
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class RiskScore(BaseModel):
    """A single point-in-time miss-probability score for a commitment.

    ``factors`` exposes the component contributions so the scoring engine is
    transparent and auditable (this is a judged differentiator).
    """

    id: str = Field(default_factory=new_id)
    commitment_id: str
    user_id: str
    score: float = Field(ge=0, le=100)
    tier: RiskTier
    factors: dict = Field(default_factory=dict)  # nested: components + weights + inputs
    rationale: str = ""
    computed_at: datetime = Field(default_factory=utcnow)


class Action(BaseModel):
    """An agent-proposed or executed action — the autonomy audit trail."""

    id: str = Field(default_factory=new_id)
    user_id: str
    commitment_id: str | None = None
    agent: AgentName = AgentName.EXECUTOR
    action_type: ActionType
    tier: RiskTier | None = None
    title: str = ""
    summary: str = ""
    payload: dict = Field(default_factory=dict)  # tool args (e.g. email to/subject/body)
    preview: str = ""  # human-readable preview shown in the Approvals tray
    status: ActionStatus = ActionStatus.PROPOSED
    result: dict | None = None  # tool result after execution
    created_at: datetime = Field(default_factory=utcnow)
    decided_at: datetime | None = None


class User(BaseModel):
    """A Kamal user: profile, working hours, and standing approval rules.

    OAuth tokens are stored encrypted in a separate record (see app.google.oauth),
    never on this model.
    """

    id: str = Field(default_factory=new_id)
    email: str = ""
    name: str = ""
    timezone: str = "Asia/Kolkata"
    work_start_hour: int = Field(default=9, ge=0, le=23)
    work_end_hour: int = Field(default=18, ge=1, le=24)
    # Per-action-type approval mode. Defaults are conservative: external sends ask.
    approval_rules: dict[str, ApprovalMode] = Field(
        default_factory=lambda: {
            ActionType.NUDGE.value: ApprovalMode.AUTO,
            ActionType.DRAFT.value: ApprovalMode.AUTO,
            ActionType.DO.value: ApprovalMode.ASK,
            ActionType.RESCHEDULE.value: ApprovalMode.ASK,
            ActionType.EXTENSION.value: ApprovalMode.ASK,
        }
    )
    is_demo: bool = False
    created_at: datetime = Field(default_factory=utcnow)
