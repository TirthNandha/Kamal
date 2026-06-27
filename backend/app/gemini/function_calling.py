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
import re
import threading
import time
from dataclasses import dataclass, field
from typing import Any

from app.gemini.client import ModelTier, get_client, model_name
from app.logging_config import get_logger
from app.tools.base import ToolRegistry

log = get_logger("gemini.loop")

# ---- Client-side throttle + 429 backoff --------------------------------- #
# The Gemini free tier enforces a low requests-per-minute cap. A full
# Orchestrator cycle makes several calls in quick succession, so we (a) space
# calls out by a minimum interval and (b) on a 429, sleep the server-suggested
# delay and retry. This keeps the live demo reliable on the free tier.
_MIN_INTERVAL_S = 1.1
_MAX_RETRIES = 2
_MAX_BACKOFF_S = 6.0
_COOLDOWN_S = 90.0  # after a rate-limit exhaustion, skip Gemini (→ fallbacks) this long
_throttle_lock = threading.Lock()
_last_call_at = [0.0]
_cooldown_until = [0.0]


class GeminiUnavailable(RuntimeError):
    """Raised when Gemini is rate-limited/cooling down so callers fall back fast."""


def gemini_cooling_down() -> bool:
    return time.monotonic() < _cooldown_until[0]


def _throttle() -> None:
    with _throttle_lock:
        wait = _MIN_INTERVAL_S - (time.monotonic() - _last_call_at[0])
        if wait > 0:
            time.sleep(wait)
        _last_call_at[0] = time.monotonic()


def _retry_delay_seconds(exc: Exception, attempt: int) -> float:
    """Server-suggested delay, capped so the first failure trips the breaker fast."""
    match = re.search(r"retry in ([\d.]+)s", str(exc), re.IGNORECASE)
    if match:
        return min(float(match.group(1)), _MAX_BACKOFF_S)
    return min(3.0 * (attempt + 1), _MAX_BACKOFF_S)


def generate_content(*, model: str, contents, config):
    """Gemini call with throttling, bounded 429 backoff, and a circuit breaker.

    The breaker means only the *first* call after quota exhaustion pays the retry
    cost; subsequent calls fail instantly (→ canned fallbacks) until cooldown ends,
    after which live calls auto-resume.
    """
    if gemini_cooling_down():
        raise GeminiUnavailable("Gemini is cooling down after a rate limit.")

    client = get_client()
    last_exc: Exception | None = None
    for attempt in range(_MAX_RETRIES):
        _throttle()
        try:
            return client.models.generate_content(model=model, contents=contents, config=config)
        except Exception as exc:  # noqa: BLE001
            if "429" in str(exc) or "RESOURCE_EXHAUSTED" in str(exc):
                last_exc = exc
                if attempt < _MAX_RETRIES - 1:
                    delay = _retry_delay_seconds(exc, attempt)
                    log.warning("Gemini 429; backing off %.1fs (attempt %d/%d)", delay, attempt + 1, _MAX_RETRIES)
                    time.sleep(delay)
                    continue
                break
            raise
    # Exhausted retries on a rate limit → open the breaker so the rest of the
    # cycle falls back immediately instead of each call re-paying the cost.
    _cooldown_until[0] = time.monotonic() + _COOLDOWN_S
    log.warning("Gemini rate-limited; opening %.0fs cooldown (using fallbacks).", _COOLDOWN_S)
    raise GeminiUnavailable(str(last_exc))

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
        response = generate_content(model=model, contents=contents, config=config)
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

    config = types.GenerateContentConfig(
        system_instruction=system_instruction, temperature=temperature
    )
    response = generate_content(model=model_name(tier), contents=prompt, config=config)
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

    config = types.GenerateContentConfig(
        system_instruction=system_instruction,
        temperature=temperature,
        response_mime_type="application/json",
        response_schema=response_schema,
    )
    response = generate_content(model=model_name(tier), contents=prompt, config=config)
    parsed = getattr(response, "parsed", None)
    if parsed is not None:
        return parsed
    return json.loads(response.text or "{}")
