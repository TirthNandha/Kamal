"""Unit tests for the Tool/ToolRegistry abstraction and the schema converter.

These are offline (no Gemini calls); the live function-calling round-trip is
exercised by scripts/smoke_test.py.
"""

import pytest

from app.gemini.function_calling import _to_gemini_schema
from app.tools.base import Tool, ToolRegistry


def _add_tool() -> Tool:
    return Tool(
        name="add",
        description="Add two integers.",
        parameters={
            "type": "object",
            "properties": {"a": {"type": "integer"}, "b": {"type": "integer"}},
            "required": ["a", "b"],
        },
        func=lambda a, b: a + b,
    )


def test_registry_execute_ok():
    registry = ToolRegistry([_add_tool()])
    assert registry.execute("add", {"a": 2, "b": 3}) == {"ok": True, "result": 5}


def test_registry_unknown_tool_returns_error():
    assert "error" in ToolRegistry().execute("nope", {})


def test_registry_captures_tool_exceptions():
    def boom():
        raise ValueError("kaboom")

    registry = ToolRegistry(
        [Tool(name="boom", description="", parameters={"type": "object", "properties": {}}, func=boom)]
    )
    out = registry.execute("boom", {})
    assert "error" in out and "ValueError" in out["error"]


def test_registry_rejects_duplicates():
    registry = ToolRegistry([_add_tool()])
    with pytest.raises(ValueError):
        registry.register(_add_tool())


def test_subset_filters_tools():
    registry = ToolRegistry([_add_tool()])
    assert registry.subset(["add"]).names() == ["add"]
    assert registry.subset(["missing"]).names() == []


def test_schema_converter_nested():
    from google.genai import types

    schema = _to_gemini_schema(
        {
            "type": "object",
            "properties": {
                "a": {"type": "integer"},
                "tags": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["a"],
        }
    )
    assert schema.type == types.Type.OBJECT
    assert "a" in schema.properties and "tags" in schema.properties
    assert schema.properties["tags"].type == types.Type.ARRAY
    assert schema.required == ["a"]
