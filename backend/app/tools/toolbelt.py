"""Per-user toolbelt — binds the real tool functions as Gemini-callable Tools.

Each Tool's func closes over the current ``user`` so the model only supplies the
logical arguments (e.g. ``max_results``) while the user context stays server-side.
The Orchestrator uses the read subset to let Gemini autonomously gather context
("Ask Kamal"); side-effect tools are listed but executed only through the
Executor's approval gate.
"""

from __future__ import annotations

from app.models import User
from app.tools.base import Tool, ToolRegistry
from app.tools.calendar_tools import read_calendar_freebusy
from app.tools.gmail_tools import scan_gmail
from app.tools.grounding_tools import web_grounded_lookup
from app.tools.risk_tools import score_risk


def build_read_toolbelt(user: User) -> ToolRegistry:
    """Read-only + reasoning tools, safe for autonomous Gemini tool-calling."""
    return ToolRegistry(
        [
            Tool(
                name="scan_gmail",
                description="Scan the user's recent inbox and return normalized messages.",
                parameters={
                    "type": "object",
                    "properties": {
                        "max_results": {"type": "integer", "description": "Max messages (default 10)."}
                    },
                },
                func=lambda max_results=10: scan_gmail(user, max_results=max_results),
            ),
            Tool(
                name="read_calendar_freebusy",
                description="Get the user's busy blocks and open working-hour slots over the next few days.",
                parameters={
                    "type": "object",
                    "properties": {
                        "days_ahead": {"type": "integer", "description": "Horizon in days (default 5)."}
                    },
                },
                func=lambda days_ahead=5: read_calendar_freebusy(user, days_ahead=days_ahead),
            ),
            Tool(
                name="score_risk",
                description="Compute a commitment's miss-probability (0-100), tier, and factors.",
                parameters={
                    "type": "object",
                    "properties": {
                        "hours_left": {"type": "number"},
                        "effort_remaining_minutes": {"type": "integer"},
                        "free_minutes_before_deadline": {"type": "integer"},
                        "max_stakeholder_importance": {"type": "integer"},
                        "behavioral_factor": {"type": "number"},
                    },
                    "required": ["hours_left", "effort_remaining_minutes", "free_minutes_before_deadline"],
                },
                func=lambda **kw: score_risk(**kw),
            ),
            Tool(
                name="web_grounded_lookup",
                description="Look something up on the web (Google Search grounded) and return a cited answer.",
                parameters={
                    "type": "object",
                    "properties": {"query": {"type": "string"}},
                    "required": ["query"],
                },
                func=lambda query: web_grounded_lookup(query),
            ),
        ]
    )
