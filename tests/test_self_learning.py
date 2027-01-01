import sys
import uuid
from unittest.mock import AsyncMock

import pytest

from benchmarks import self_learning as learning
from services import native, meko_client


@pytest.fixture
def account(monkeypatch):
    pack = str(uuid.uuid4())
    monkeypatch.setattr(meko_client, "DATAPACK_ID", pack)
    def schema(*keys):
        return {"type": "object", "additionalProperties": False,
                "properties": {k: {"type": "string"} for k in ("datapack_id", "conversation_id", *keys)}}
    catalog = {"selflearning_status": schema("last"), "selflearning_verify": schema("log_id", "test_prompt_id")}
    monkeypatch.setattr(native, "schemas", AsyncMock(return_value=catalog))
    call = AsyncMock(return_value={"outcome": "improved", "indexing": False,
                                   "nothing_added_since_last_run": False})
    monkeypatch.setattr(meko_client, "call_tool", call)
    return pack, call


def test_default_offline_does_not_print_target(monkeypatch, capsys, account):
    _, call = account
    uid = str(uuid.uuid4())
    monkeypatch.setattr(sys, "argv", ["self_learning", "--log-id", uid])
    learning.main()
    output = capsys.readouterr().out
    assert uid not in output and '"external_calls": 0' in output
    call.assert_not_called()
    native.schemas.assert_not_called()


@pytest.mark.asyncio
async def test_status_is_scoped_and_sanitized(account):
    pack, call = account
    call.return_value = {"summary": {"counts": {"mid": 1}}, "prompt": "private",
                         "todos": [{"todo_id": "refresh_sources", "query": "private"}]}
    result = await learning.run()
    call.assert_awaited_once_with("selflearning_status", {"last": "14d", "datapack_id": pack})
    assert "private" not in str(result) and pack not in str(result)
    assert result["recognized_actions"] == ["refresh_sources"]
    assert result["recognized_counts"] == {"summary.counts.mid": 1}
    assert learning.status_summary({"other": "private"})["interpretation"] == "unrecognized"


@pytest.mark.asyncio
@pytest.mark.parametrize("key", ["log_id", "test_prompt_id"])
async def test_one_replay_and_no_scope_leak(account, key):
    pack, call = account
    uid = str(uuid.uuid4())
    result = await learning.run(**{key: uid})
    call.assert_awaited_once_with("selflearning_verify", {"datapack_id": pack, key: uid})
    assert result["new_improvement_confirmed"] and not result["repair_authorized"]
    assert uid not in str(result) and pack not in str(result)


@pytest.mark.parametrize("update", [{"indexing": True}, {"nothing_added_since_last_run": True},
                                    {"indexing": None}, {"outcome": "no_baseline"}, {"outcome": "unknown"}])
def test_no_false_claims(update):
    payload = {"outcome": "improved", "indexing": False, "nothing_added_since_last_run": False, **update}
    assert not learning.verify_summary(payload)["new_improvement_confirmed"]


@pytest.mark.asyncio
async def test_no_call_on_bad_target_or_missing_tool(account):
    _, call = account
    for args in [{"log_id": ""}, {"log_id": "invalid"}, {"test_prompt_id": "x", "log_id": "y"}]:
        with pytest.raises(ValueError):
            await learning.run(**args)
    native.schemas.assert_not_called()
    native.schemas.return_value = {}
    with pytest.raises(ValueError):
        await learning.run()
    call.assert_not_awaited()


@pytest.mark.asyncio
async def test_replay_timeout_is_never_retried(account):
    _, call = account
    call.side_effect = TimeoutError()
    with pytest.raises(TimeoutError):
        await learning.run(log_id=str(uuid.uuid4()))
    call.assert_awaited_once()
