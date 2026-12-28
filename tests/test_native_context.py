import pytest
from benchmarks.native_context import scoped_arguments, context_summary


def test_scope_required():
    with pytest.raises(ValueError):
        scoped_arguments({"properties": {}}, {"datapack_id": "pack"})


def test_schema_filters_optional_fields():
    schema = {"properties": {"datapack_id": {}, "query": {}}, "required": ["query"]}
    assert scoped_arguments(schema, {"datapack_id": "pack", "query": "test", "extra": 1}) == {"datapack_id": "pack", "query": "test"}


def test_unknown_required_field():
    with pytest.raises(ValueError):
        scoped_arguments({"properties": {"datapack_id": {}, "unknown": {}}, "required": ["unknown"]}, {"datapack_id": "pack"})


def test_missing_bucket_is_not_empty():
    result = context_summary({"memory": [], "knowledge_base": {"results": [1], "status": "ok"}})
    assert result["sources"]["memory"]["count"] == 0
    assert result["sources"]["knowledge_base"]["count"] == 1
    assert result["sources"]["conversation"]["count"] is None


@pytest.mark.asyncio
async def test_pagination_uses_pinned_sdk():
    from types import SimpleNamespace
    from benchmarks.native_context import discover

    class Session:
        async def list_tools(self, *, params):
            if params is None:
                return SimpleNamespace(next_cursor="more", tools=[])
            assert params.cursor == "more"
            tool = SimpleNamespace(name="memory_add", input_schema={"type": "object"})
            return SimpleNamespace(next_cursor=None, tools=[tool])

    assert await discover(Session()) == {"memory_add": {"type": "object"}}


@pytest.mark.asyncio
async def test_repeated_cursor_stops():
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from benchmarks.native_context import discover
    session = AsyncMock()
    session.list_tools.return_value = SimpleNamespace(next_cursor="same", tools=[])
    with pytest.raises(RuntimeError, match="pagination"):
        await discover(session)
    assert session.list_tools.await_count == 2


def test_type_mismatch_rejected():
    from jsonschema import ValidationError
    with pytest.raises(ValidationError):
        scoped_arguments({"properties": {"datapack_id": {"type": "integer"}}},
                         {"datapack_id": "pack"})
