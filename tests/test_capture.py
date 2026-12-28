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


@pytest.mark.asyncio
async def test_usage_is_per_model_call_and_never_estimated(sink, report):
    catalog, mock = sink
    catalog["track_token_usage"] = schema("message_id", "name", "model", "input_tokens",
                                          "output_tokens", "total_tokens")
    model = dict(llm_called=True, reported_model="returned-model", input_tokens=5,
                 output_tokens=7, total_tokens=17)
    report.update(triage={**model, "llm_called": False}, diagnosis={"diagnosis": model},
                  resolution={**model, "total_tokens": None}, verification={**model, "input_tokens": True})
    result = await capture(report, "cid", pack="pack", catalog=catalog)
    assert result["usage"] == "1 sent, 2 incomplete"
    assert mock.await_count == 2
    name, args = mock.await_args.args
    assert name == "track_token_usage"
    assert args == dict(message_id="m", conversation_id="cid", datapack_id="pack", name="diagnosis",
                        model="returned-model", input_tokens=5, output_tokens=7, total_tokens=17)


@pytest.mark.asyncio
async def test_no_token_submission_on_recall(sink, report):
    catalog, mock = sink
    report["route"] = "RECALL"
    assert (await capture(report, "cid", pack="pack", catalog=catalog))["usage"] == "0 sent, 0 incomplete"
    assert mock.await_count == 1


def test_missing_counts_remain_unknown():
    from benchmarks.live_compare import summarize
    result = summarize([dict(mode="adaptive", status="completed", wall_seconds=1,
                             metrics={"llm_calls": 2, "total_tokens": None})])
    assert result["adaptive"]["reported_tokens"] is None
