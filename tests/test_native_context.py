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


def test_nested_context_counts_matches_without_disclosing_contents():
    result = context_summary({
        "agent_hint": "private", "match_quality": "mid", "token_savings": {},
        "results": {
            "memory": [{"memory": "private"}, {"memory": "another"}],
            "knowledge_base": {"status": "ok", "results": []},
            "conversation": {"hits": [{"message": "private"}], "thread": [1, 2, 3]},
        },
    })
    assert result == {"match_quality": "mid", "sources": {
        "memory": {"count": 2, "status": "returned"},
        "knowledge_base": {"count": 0, "status": "ok"},
        "conversation": {"count": 1, "status": "returned"},
    }}


def test_failed_missing_and_unsearched_buckets_do_not_imply_zero():
    sources = context_summary({"results": {
        "memory": None, "knowledge_base": {"status": "failed"},
        "conversation": {"thread": []},
    }})["sources"]
    assert sources["knowledge_base"]["status"] == "failed"
    assert all(source["count"] is None for source in sources.values())


@pytest.mark.parametrize("results", [None, [], "unexpected", {"memory": {"results": "invalid"}}])
def test_unknown_results_do_not_fall_back_to_unrelated_top_level_fields(results):
    sources = context_summary({"results": results, "memory": []})["sources"]
    assert sources["memory"] == {"count": None, "status": "unrecognized"}
