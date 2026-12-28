import json
from unittest.mock import AsyncMock
import pytest
from services import native
from services.capture import capture


def schema(*names):
    return {"properties": {k: {} for k in ("datapack_id", "conversation_id", *names)}}


@pytest.fixture
def sink(monkeypatch):
    monkeypatch.setenv("OPSHIVE_CAPTURE", "1")
    catalog = {"conversation_add_message": schema("input", "output", "seed", "agent_id")}
    mock = AsyncMock(return_value={"message_id": "m"})
    monkeypatch.setattr(native.meko_client, "call_tool", mock)
    return catalog, mock


@pytest.fixture
def report():
    return dict(run_id="123", incident="secret text", route="INVESTIGATE", reason="Contradiction",
                decision_trace=[dict(memory_id="memory-1", status="rejected", reason="Inactive")])


@pytest.mark.asyncio
async def test_capture_has_reason_and_no_raw_incident(sink, report):
    catalog, mock = sink
    status = await capture(report, "cid", pack="pack", catalog=catalog)
    assert status["conversation"] == "saved"
    name, args = mock.await_args.args
    assert name == "conversation_add_message" and args["seed"] == "123"
    assert "secret text" not in str(args)
    payload = json.loads(args["output"])
    assert payload["memories"][0]["id"] == "memory-1"
    assert payload["outcome"] == "no repair executed" and payload["reason"] == "Contradiction"


@pytest.mark.asyncio
async def test_unknown_schema_and_disabled_are_noops(sink, report, monkeypatch):
    catalog, mock = sink
    assert "unsupported" in (await capture(report, "cid", pack="p", catalog={}))["conversation"]
    monkeypatch.delenv("OPSHIVE_CAPTURE")
    assert (await capture(report, "cid", pack="p", catalog=catalog))["conversation"] == "disabled"
    mock.assert_not_awaited()


@pytest.mark.asyncio
async def test_failed_write_never_retried(sink, report):
    catalog, mock = sink
    mock.side_effect = RuntimeError("sensitive")
    status = await capture(report, "cid", pack="p", catalog=catalog)
    assert "failed" in status["conversation"] and "sensitive" not in str(status)
    assert mock.await_count == 1
