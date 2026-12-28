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


@pytest.mark.asyncio
@pytest.mark.parametrize("healthy,error,executed,expected", [
    (True, None, True, True), (False, None, True, False),
    (True, "error", True, False), (True, None, False, False),
])
async def test_only_verified_and_sanitized_artifact(sink, report, healthy, error, executed, expected):
    import base64
    catalog, mock = sink
    catalog["artifact_put"] = schema("agent_id", "content_type", "content_base64", "filename")
    mock.return_value = {"message_id": "m", "content_hash": "test"}
    before = dict(application_connected=False, port_matches=False, service_running=True,
                  service="redis", service_port=1234, unexpected="secret")
    report.update(scenario="wrong_port", run_id="a"*32, route="RECALL", before=before,
                  after={**before, "port_matches": True, "application_connected": healthy},
                  recovery_verified=True, repair_error=error, repair_executed=executed)
    status = await capture(report, "cid", pack="demo", catalog=catalog)
    assert mock.await_count == 1 + int(expected)
    if expected:
        name, args = mock.await_args.args
        assert name == "artifact_put" and status["artifact"] == "saved"
        data = base64.b64decode(args["content_base64"]).decode()
        assert "secret" not in data and "1234" not in data
        assert json.loads(data)["after"]["application_connected"] is True
