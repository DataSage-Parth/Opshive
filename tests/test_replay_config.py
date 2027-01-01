import asyncio
from unittest.mock import AsyncMock

import pytest

from agents import orchestrator
from services import meko_client
from laboratory import replay


@pytest.mark.parametrize("pack", ["test-pack-a", "test-pack-b"])
def test_replay_uses_configured_pack(monkeypatch, pack):
    monkeypatch.setattr(meko_client, "DATAPACK_ID", pack)
    created = []
    def immune_factory(datapack_id):
        created.append(datapack_id)
        return object()
    monkeypatch.setattr(replay, "MemoryImmuneSystem", immune_factory)
    monkeypatch.setattr(replay, "record_repair_outcome", lambda **kw: {"recorded": False})
    monkeypatch.setattr(replay, "save_replay", lambda report: None)
    process = AsyncMock(return_value={
        "route": "INVESTIGATE", "decision": {"reason": "fixture"},
        "resolution": {"response": "fixture"}, "run_id": "fixture",
        "immune_system": {}, "metrics": {}, "execution_trace": []
    })
    monkeypatch.setattr(orchestrator, "process_incident", process)
    result = asyncio.run(replay.replay_incident("wrong_port"))
    assert created == [pack]
    assert result["datapack_id"] == pack
    assert meko_client.DATAPACK_ID == pack
    assert result["repair_executed"] is False


def test_missing_datapack_rejected(monkeypatch):
    monkeypatch.setattr(meko_client, "DATAPACK_ID", "")
    with pytest.raises(RuntimeError, match="MEKO_DATAPACK_ID"):
        asyncio.run(replay.replay_incident("wrong_port"))
