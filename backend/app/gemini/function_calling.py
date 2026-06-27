"""Gemini function-calling loop — the core agent runtime primitive.

Given a user message and a :class:`ToolRegistry`, this drives a *manual*
function-calling loop: Gemini decides which tool to call, we execute it
(through the registry, with logging), feed the result back, and repeat until the
model returns a final text answer or we hit the step limit.

We use manual declarations (not auto-executed Python callables) so the
Orchestrator keeps full control over execution — essential for approval gates,
logging, and the autonomy audit trail. Verified against google-genai 1.38.

Google technology: Google Gemini API (function calling + structured JSON output).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from app.gemini.client import ModelTier, get_client, model_name
from app.logging_config import get_logger
from app.tools.base import ToolRegistry

log = get_logger("gemini.loop")

# JSON-Schema "type" -> Gemini Type enum name.
_TYPE_MAP = {
    "object": "OBJECT",
    "string": "STRING",
    "number": "NUMBER",
    "integer": "INTEGER",
    "boolean": "BOOLEAN",
    "array": "ARRAY",
}


def _to_gemini_schema(node: dict):
    """Convert a JSON-Schema-style dict into a ``google.genai.types.Schema``."""
    from google.genai import types

    json_type = str(node.get("type", "string")).lower()
    kwargs: dict[str, Any] = {"type": getattr(types.Type, _TYPE_MAP.get(json_type, "STRING"))}
    if "description" in node:
        kwargs["description"] = node["description"]
    if "enum" in node:
        kwargs["enum"] = [str(v) for v in node["enum"]]
    if json_type == "object":
        props = node.get("properties", {})
        kwargs["properties"] = {k: _to_gemini_schema(v) for k, v in props.items()}
        if node.get("required"):
            kwargs["required"] = list(node["required"])
    if json_type == "array" and "items" in node:
        kwargs["items"] = _to_gemini_schema(node["items"])
    return types.Schema(**kwargs)


@dataclass
class ToolCall:
    """A single tool invocation made during a loop (for the audit trail)."""

    name: str
    args: dict
    result: dict


@dataclass
class LoopResult:
    """The outcome of a function-calling loop."""

    text: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    steps: int = 0
    hit_step_limit: bool = False


def run_tool_loop(
    *,
    user_message: str,
    registry: ToolRegistry,
    tier: ModelTier = "fast",
    system_instruction: str | None = None,
    max_steps: int = 8,
    temperature: float = 0.2,
) -> LoopResult:
    """Run Gemini with tools until it produces a final answer.

    Returns a :class:`LoopResult` with the final text and the ordered list of
    tool calls made (the data the Agent Activity Feed renders).
    """
    from google.genai import types

    client = get_client()
    model = model_name(tier)

    declarations = [
        types.FunctionDeclaration(
            name=t.name,
            description=t.description,
            parameters=_to_gemini_schema(t.parameters),
        )
        for t in registry.all()
    ]
    tools_cfg = [types.Tool(function_declarations=declarations)] if declarations else None
    config = types.GenerateContentConfig(
        system_instruction=system_instruction,
        tools=tools_cfg,
        temperature=temperature,
    )

    contents = [types.Content(role="user", parts=[types.Part(text=user_message)])]
    calls: list[ToolCall] = []

    for step in range(1, max_steps + 1):
        response = client.models.generate_content(model=model, contents=contents, config=config)
        candidate = response.candidates[0]
        parts = candidate.content.parts or []
        function_calls = [p.function_call for p in parts if getattr(p, "function_call", None)]

        if not function_calls:
            return LoopResult(text=response.text or "", tool_calls=calls, steps=step)

        # Record the model's tool-calling turn, then answer each call.
        contents.append(candidate.content)
        response_parts = []
        for fc in function_calls:
            args = dict(fc.args or {})
            envelope = registry.execute(fc.name, args)
            calls.append(ToolCall(name=fc.name, args=args, result=envelope))
            response_parts.append(
                types.Part.from_function_response(name=fc.name, response=envelope)
            )
        contents.append(types.Content(role="user", parts=response_parts))

    log.warning("run_tool_loop hit step limit (%d) without a final answer", max_steps)
    return LoopResult(text="", tool_calls=calls, steps=max_steps, hit_step_limit=True)


def generate_text(
    *,
    prompt: str,
    tier: ModelTier = "fast",
    system_instruction: str | None = None,
    temperature: float = 0.4,
) -> str:
    """One-shot text generation (no tools)."""
    from google.genai import types

    client = get_client()
    config = types.GenerateContentConfig(
        system_instruction=system_instruction, temperature=temperature
    )
    response = client.models.generate_content(
        model=model_name(tier), contents=prompt, config=config
    )
    return response.text or ""


def generate_json(
    *,
    prompt: str,
    response_schema: Any,
    tier: ModelTier = "fast",
    system_instruction: str | None = None,
    temperature: float = 0.2,
) -> Any:
    """Structured-output generation.

    ``response_schema`` may be a pydantic model class or a ``types.Schema``.
    Returns the parsed object (pydantic instance) when available, else a dict.
    """
    from google.genai import types

    client = get_client()
    config = types.GenerateContentConfig(
        system_instruction=system_instruction,
        temperature=temperature,
        response_mime_type="application/json",
        response_schema=response_schema,
    )
    response = client.models.generate_content(
        model=model_name(tier), contents=prompt, config=config
    )
    parsed = getattr(response, "parsed", None)
    if parsed is not None:
        return parsed
    return json.loads(response.text or "{}")
