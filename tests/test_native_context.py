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
