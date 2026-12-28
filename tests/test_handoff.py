import json
import uuid

import pytest
from fastapi.testclient import TestClient

import webapp
from laboratory import handoff as demo
from services import meko_client
from services.memory_immune import MemoryImmuneSystem


class FakeMeko:
    def __init__(self):
        self.calls = []
        self.records = []

    async def schemas(self):
        fields = {"conversation_create": ["title"], "memory_add": ["text", "conversation_id", "metadata"],
                  "memory_search": ["query", "conversation_id", "limit"]}
        return {tool: {"properties": {key: {} for key in keys + ["agent_id", "datapack_id"]}}
                for tool, keys in fields.items()}

    async def call(self, name, args):
        self.calls.append((name, args))
        if name == "conversation_create":
            return {"id": str(uuid.uuid4())}
        if name == "memory_add":
            mid = str(uuid.uuid4())
            self.records.append(dict(id=mid, agent_id=args["agent_id"], memory=args["text"],
                                     metadata=args["metadata"], raw_similarity_score=0.87))
            return {"results": [{"id": mid, "event": "ADD"}]}
        assert name == "memory_search"
        assert "REDIS-" not in args["query"]
        return {"results": self.records}


@pytest.fixture
def provider(monkeypatch, tmp_path):
    fake = FakeMeko()
    for key in ("MEKO_DEMO_DATAPACK_ID", "MEKO_DATAPACK_ID"):
        monkeypatch.setenv(key, str(uuid.uuid4()))
    monkeypatch.setenv("MEKO_API_KEY", "dummy")
    monkeypatch.setenv("MEKO_MCP_URL", "http://127.0.0.1:1")
    monkeypatch.setattr(demo, "RECEIPTS", tmp_path)
    monkeypatch.setattr(demo, "MemoryImmuneSystem", lambda pack, *args: MemoryImmuneSystem(pack, tmp_path / "test.db"))
    monkeypatch.setattr(demo.native, "schemas", fake.schemas)
    monkeypatch.setattr(meko_client, "call_tool", fake.call)
    return fake


def post(operation, case="wrong_port"):
    return TestClient(webapp.app).post("/api/handoff/" + operation, params={"scenario": case},
                                       headers={"X-OpsHive-Token": webapp.session_token})


def test_handoff_http_both_cases(provider):
    assert post("seed").json()["stored"] == 2
    assert post("seed").status_code == 409
    for case in demo.CASES:
        result = post("live", case).json()
        assert result["route"] == "RECALL" and result["recovery_verified"]
        assert all(result["checks"].values()) and result["metrics"]["llm_calls"] == 0
    assert [name for name, _ in provider.calls].count("memory_search") == 2
    assert len(provider.records) == 2
    for name, args in provider.calls:
        assert args["datapack_id"] == demo.demo_pack()
        if name != "conversation_create":
            assert args["agent_id"] == (demo.READER if name == "memory_search" else demo.WRITER)


@pytest.mark.parametrize("field,value", [
    ("agent_id", "other"), ("id", "other"), ("metadata", "bad"), ("metadata", {}),
    ("status", "draft"), ("incident_id", "REDIS-STOPPED-01"), ("handoff_id", "wrong"),
    ("lifecycle", "outdated"), ("raw_similarity_score", 0.1),
])
def test_no_repair_on_unproven_roundtrip(provider, field, value):
    assert post("seed").status_code == 200
    row = provider.records[0]
    if field in row:
        row[field] = value
    else:
        row["metadata"] = {**json.loads(row["metadata"]), field: value}
    result = post("live").json()
    assert not result["repair_executed"] and not result["after"]["application_connected"]


def test_scope_and_token(provider, monkeypatch):
    assert TestClient(webapp.app).post("/api/handoff/seed").status_code == 403
    monkeypatch.setenv("MEKO_DATAPACK_ID", demo.demo_pack())
    assert post("seed").status_code == 503
    assert not provider.calls


def test_simulation(provider):
    assert post("offline", "service_stopped").json()["recovery_verified"]
    assert not provider.calls


def test_incompatible_server_never_writes(provider, monkeypatch):
    async def no_tools():
        return {}
    monkeypatch.setattr(demo.native, "schemas", no_tools)
    assert post("seed").status_code == 502
    assert not provider.calls


def test_readiness_splits_meko_from_gemini(provider, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY")
    data = webapp.status()
    assert data["handoff_ready"] and not data["live_ready"] and not data["capture_enabled"]
    assert post("seed").status_code == 200
    assert post("live").json()["recovery_verified"]
