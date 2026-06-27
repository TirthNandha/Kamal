"""Canned demo content — the bulletproof fallback when Gemini is unavailable.

The free Gemini tier has a daily request quota. If it is exhausted (or the key is
missing) during judging, the agents fall back to these pre-baked LLM outputs so
the killer demo still runs end-to-end. Crucially, only the *LLM-generated* pieces
are canned — the deterministic parts (the Planner's scheduler, the Risk engine,
the Executor's escalation ladder) still run for real over this data, so the demo
exercises the genuine pipeline.

Keyed by the seed email id (``source_ref``) so canned content lines up with the
seeded inbox in :mod:`app.demo.seed_data`.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from app.demo.seed_data import DEMO_TZ
from app.gemini.schemas import (
    ExtractedCommitment,
    ExtractedStakeholder,
    ExtractionResult,
    PlannedSubtask,
)


def _now_local() -> datetime:
    return datetime.now(ZoneInfo(DEMO_TZ))


# Pre-written, high-quality deliverable draft for the hero commitment.
_INVESTOR_DRAFT = """Subject: Materials for the IC — financial model + traction summary

Hi Priya,

Thanks for the heads-up on the timeline — here are the two items for the committee.

ONE-PAGE TRACTION SUMMARY
• MRR: $[CURRENT_MRR], up [GROWTH]% MoM over the last 6 months
• Net revenue retention: [NRR]% | Logo retention: [LOGO_RETENTION]%
• Customers: [N] paying teams, including [LOGO 1], [LOGO 2], [LOGO 3]
• Pipeline: $[PIPELINE] in active opportunities, [N] in late stage
• Efficiency: CAC payback ~[X] months; burn multiple [Y]

FINANCIAL MODEL (attached: 3-year projection)
• Base case to $[ARR_TARGET] ARR by end of year 3
• Key drivers: [driver 1], [driver 2]; assumptions documented on the "Assumptions" tab
• Sensitivity tab included for growth-rate and churn scenarios

Happy to walk the partners through any of this live before the meeting — just say the
word. Thanks again for championing this.

Best,
[Your name]"""

_PR_REVIEW_DRAFT = """Subject: PR #482 (billing refactor) — reviewed

Hi Arjun,

Reviewed PR #482. Overall it's solid and safe to merge after two small things:

1. The proration path in `calculate_invoice()` should guard against a zero-day
   billing period (currently divides by period length).
2. Add a test for the mid-cycle plan-change case — the new code handles it, but
   it's the kind of thing that regresses silently.

Nothing blocking beyond those. Nice cleanup on the tax-rounding logic. Approving
once the divide-by-zero guard is in.

Thanks!"""


# source_ref -> canned definition.
CANNED: dict[str, dict] = {
    "msg_investor_followup": {
        "title": "Send updated financial model & one-page traction summary to Elevate Ventures",
        "description": "Priya at Elevate Ventures needs the 3-year financial model and a one-page "
        "traction summary by tomorrow EOD to circulate to the investment committee.",
        "deadline": lambda n: (n + timedelta(days=1)).replace(hour=18, minute=0, second=0, microsecond=0),
        "effort": 240,
        "stakeholders": [ExtractedStakeholder(name="Priya Nair", email="priya@elevate.vc", importance=5)],
        "subtasks": [
            PlannedSubtask(title="Locate the latest 3-year financial model file", effort_minutes=15, depends_on=[]),
            PlannedSubtask(title="Update projections with current actuals & assumptions", effort_minutes=120, depends_on=[0]),
            PlannedSubtask(title="Compile MRR, growth rate, retention, and key logos", effort_minutes=30, depends_on=[]),
            PlannedSubtask(title="Draft the one-page traction summary", effort_minutes=45, depends_on=[2]),
            PlannedSubtask(title="Review the model and summary for accuracy", effort_minutes=20, depends_on=[1, 3]),
            PlannedSubtask(title="Email both deliverables to Priya", effort_minutes=10, depends_on=[4]),
        ],
        "draft": _INVESTOR_DRAFT,
    },
    "msg_pr_review": {
        "title": "Review the billing refactor PR #482 for Arjun",
        "description": "Arjun needs the large billing-refactor PR #482 reviewed within two days so it "
        "can merge and unblock QA. It's a sizeable change touching invoicing and proration.",
        "deadline": lambda n: (n + timedelta(days=2)).replace(hour=17, minute=0, second=0, microsecond=0),
        "effort": 90,
        "stakeholders": [ExtractedStakeholder(name="Arjun", email="arjun@yourstartup.com", importance=3)],
        "subtasks": [
            PlannedSubtask(title="Pull the PR branch and run the existing tests", effort_minutes=15, depends_on=[]),
            PlannedSubtask(title="Read the PR description and linked issues", effort_minutes=10, depends_on=[]),
            PlannedSubtask(title="Review invoicing + proration logic carefully", effort_minutes=40, depends_on=[0, 1]),
            PlannedSubtask(title="Check test coverage for edge cases", effort_minutes=15, depends_on=[2]),
            PlannedSubtask(title="Leave comments or approve the PR", effort_minutes=10, depends_on=[3]),
        ],
        "draft": _PR_REVIEW_DRAFT,
    },
    "msg_invoice": {
        "title": "Ensure AWS payment method is current (invoice $842.10)",
        "description": "AWS invoice of $842.10 is due in two days; confirm the payment method is valid.",
        "deadline": lambda n: (n + timedelta(days=2)).replace(hour=18, minute=0, second=0, microsecond=0),
        "effort": 15,
        "stakeholders": [],
        "subtasks": [
            PlannedSubtask(title="Log in to the AWS Billing console", effort_minutes=5, depends_on=[]),
            PlannedSubtask(title="Verify or refresh the payment method", effort_minutes=5, depends_on=[0]),
            PlannedSubtask(title="Confirm the invoice is scheduled for payment", effort_minutes=5, depends_on=[1]),
        ],
        "draft": "",
    },
}


def canned_extraction() -> ExtractionResult:
    """Return the demo commitments as if the Watcher had just extracted them."""
    now = _now_local()
    commitments = []
    for source_ref, spec in CANNED.items():
        commitments.append(
            ExtractedCommitment(
                is_commitment=True,
                title=spec["title"],
                description=spec["description"],
                source_ref=source_ref,
                hard_deadline=spec["deadline"](now).isoformat(),
                estimated_effort_minutes=spec["effort"],
                stakeholders=spec["stakeholders"],
                confidence=0.95,
            )
        )
    return ExtractionResult(commitments=commitments)


def canned_subtasks(source_ref: str) -> list[PlannedSubtask] | None:
    spec = CANNED.get(source_ref)
    return list(spec["subtasks"]) if spec else None


def canned_draft(source_ref: str) -> str | None:
    spec = CANNED.get(source_ref)
    return spec["draft"] if spec and spec["draft"] else None
