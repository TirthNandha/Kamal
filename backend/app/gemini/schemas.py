"""Pydantic schemas for Gemini structured (JSON) output.

These are the typed contracts agents force Gemini to return, so we never parse
free-form text. Kept separate from the domain models because they're the LLM's
view (strings for dates, a confidence/flag for filtering) which we then map onto
the canonical domain objects.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


# --------------------------- Watcher (extraction) --------------------------- #
class ExtractedStakeholder(BaseModel):
    name: str = ""
    email: str = ""
    importance: int = Field(default=3, ge=1, le=5)


class ExtractedCommitment(BaseModel):
    is_commitment: bool = Field(description="True only if this is a real task/obligation the user must act on.")
    title: str = Field(description="Short imperative title, e.g. 'Send investor financial model'.")
    description: str = ""
    source_ref: str = Field(default="", description="Identifier of the source item (e.g. email id).")
    hard_deadline: str | None = Field(default=None, description="ISO 8601 datetime of a firm deadline, or null.")
    soft_deadline: str | None = Field(default=None, description="ISO 8601 datetime of a soft target, or null.")
    estimated_effort_minutes: int = Field(default=60, description="Rough effort to complete, in minutes.")
    stakeholders: list[ExtractedStakeholder] = Field(default_factory=list)
    confidence: float = Field(default=0.5, ge=0, le=1)


class ExtractionResult(BaseModel):
    commitments: list[ExtractedCommitment] = Field(default_factory=list)


# --------------------------- Planner (decomposition) ------------------------ #
class PlannedSubtask(BaseModel):
    title: str
    effort_minutes: int = Field(default=30, description="Estimated effort for this subtask.")
    depends_on: list[int] = Field(
        default_factory=list, description="Indices (0-based) of subtasks that must finish first."
    )


class PlanResult(BaseModel):
    subtasks: list[PlannedSubtask] = Field(default_factory=list)
    rationale: str = ""
