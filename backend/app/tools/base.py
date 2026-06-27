"""Tool abstraction for the agent system.

A :class:`Tool` wraps a plain Python function so it can be (a) exposed to Gemini
as a callable function-declaration and (b) executed by the Orchestrator with
validation and logging. Tools flagged ``side_effect=True`` perform real-world
actions (send email, create event) and are gated through the Approvals tray by
the Executor (phase 3) rather than executed blindly.

Keeping this module free of any ``google.genai`` import means tools can be unit
tested without the SDK; the Gemini conversion lives in
:mod:`app.gemini.function_calling`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

from app.logging_config import get_logger

log = get_logger("tools")


@dataclass
class Tool:
    """A single callable tool exposed to agents.

    Attributes:
        name: snake_case identifier the model uses to call the tool.
        description: what the tool does (the model reads this to decide to call it).
        parameters: JSON-Schema-style dict, e.g.
            ``{"type": "object", "properties": {...}, "required": [...]}``.
        func: the Python callable invoked with the model-provided kwargs.
        side_effect: True if calling it changes the outside world (gated for approval).
    """

    name: str
    description: str
    parameters: dict
    func: Callable[..., Any]
    side_effect: bool = False

    def run(self, args: dict) -> Any:
        """Execute the tool with validated kwargs, returning its result."""
        return self.func(**args)


class ToolRegistry:
    """A named collection of tools available to an agent."""

    def __init__(self, tools: list[Tool] | None = None) -> None:
        self._tools: dict[str, Tool] = {}
        for tool in tools or []:
            self.register(tool)

    def register(self, tool: Tool) -> Tool:
        if tool.name in self._tools:
            raise ValueError(f"Tool '{tool.name}' already registered")
        self._tools[tool.name] = tool
        return tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def names(self) -> list[str]:
        return list(self._tools)

    def all(self) -> list[Tool]:
        return list(self._tools.values())

    def subset(self, names: list[str]) -> "ToolRegistry":
        """Return a new registry containing only the named tools (per-agent toolsets)."""
        return ToolRegistry([self._tools[n] for n in names if n in self._tools])

    def execute(self, name: str, args: dict) -> dict:
        """Execute a tool by name, returning a JSON-able result envelope.

        Never raises: a missing tool or a tool error is returned as
        ``{"error": ...}`` so the agent loop can observe and recover.
        """
        tool = self._tools.get(name)
        if tool is None:
            log.warning("Tool '%s' not found", name)
            return {"error": f"unknown tool: {name}"}
        try:
            result = tool.run(args)
            log.info(
                "tool executed",
                extra={"extra": {"tool": name, "args": args, "side_effect": tool.side_effect}},
            )
            return {"ok": True, "result": result}
        except Exception as exc:  # noqa: BLE001 - surface any tool failure to the model
            log.exception("Tool '%s' failed", name)
            return {"error": f"{type(exc).__name__}: {exc}"}
