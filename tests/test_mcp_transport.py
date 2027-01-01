"""Real pinned SDK and JSON envelopes, in-process MCP fixture. No provider."""
import json
import uuid
from functools import partial

import httpx2
import pytest
from mcp.server import MCPServer

from benchmarks.native_context import experiment
from benchmarks import context_review
from laboratory import handoff
from services import meko_client
from services.memory_immune import MemoryImmuneSystem


@pytest.mark.asyncio
async def test_mcp_wire_roundtrip(monkeypatch, tmp_path):
    server = MCPServer("offline-contract")
    records, turns, artifacts = [], [], []

    @server.tool()
    def conversation_create(agent_id: str, title: str, datapack_id: str) -> dict:
        return {"id": str(uuid.uuid4())}

    @server.tool()
    def context_search(query: str, conversation_id: str, datapack_id: str) -> dict:
        return {"result": json.dumps({
            "agent_hint": "fixture", "match_quality": "mid", "token_savings": {},
            "results": {"memory": [{"id": "mock"}], "knowledge_base": [],
                        "conversation": {"hits": [], "thread": []}},
        })}

    @server.tool()
    def knowledgebase_search(query: str, conversation_id: str, datapack_id: str, agent_id: str, limit: int) -> dict:
        assert query == context_review.QUESTION and limit == 3
        assert agent_id == context_review.REVIEWER and datapack_id == meko_client.DATAPACK_ID
        return {"result": json.dumps({"results": [{"document_id": "fixture",
                                                   "chunk_text": context_review.ARTICLE.read_text(encoding="utf-8")}]})}

    @server.tool()
    def memory_add(text: str, metadata: str, conversation_id: str, agent_id: str, datapack_id: str) -> dict:
        mid = str(uuid.uuid4())
        records.append(dict(id=mid, metadata=json.loads(metadata), memory=text,
                            agent_id=agent_id, raw_similarity_score=0.81))
        return {"result": json.dumps({"results": [{"event": "ADD", "id": mid}]})}

    @server.tool()
    def memory_search(query: str, limit: int, conversation_id: str, agent_id: str, datapack_id: str) -> dict:
        return {"result": json.dumps({"results": records})}

    @server.tool()
    def conversation_add_message(input: str, output: str, seed: str, conversation_id: str,
                                 agent_id: str, datapack_id: str) -> dict:
        turns.append(json.loads(output))
        return {"message_id": seed, "conversation_id": conversation_id}

    @server.tool()
    def artifact_put(content_type: str, filename: str, content_base64: str, conversation_id: str,
                     agent_id: str, datapack_id: str) -> dict:
        artifacts.append(filename)
        return {"content_hash": "fixture"}

    app = server.streamable_http_app(json_response=True, stateless_http=True)
    monkeypatch.setattr(httpx2, "AsyncClient", partial(httpx2.AsyncClient,
                        transport=httpx2.ASGITransport(app=app), trust_env=False))
    monkeypatch.setenv("MEKO_MCP_URL", "http://127.0.0.1:8000/mcp")
    monkeypatch.setenv("MEKO_API_KEY", "dummy")
    monkeypatch.setenv("MEKO_DEMO_DATAPACK_ID", str(uuid.uuid4()))
    monkeypatch.setenv("OPSHIVE_CAPTURE", "1")
    monkeypatch.setenv("MEKO_DATAPACK_ID", str(uuid.uuid4()))
    monkeypatch.setattr(meko_client, "DATAPACK_ID", str(uuid.uuid4()))
    monkeypatch.setattr(handoff, "RECEIPTS", tmp_path)
    monkeypatch.setattr(handoff, "MemoryImmuneSystem", partial(MemoryImmuneSystem, db_path=tmp_path / "test.db"))
    async with app.router.lifespan_context(app):
        assert await context_review.search() == {ref: True for ref in context_review.REFERENCES}
        probe = await experiment("synthetic")
        assert probe["repair_authorized"] is False
        assert probe["summary"]["sources"]["memory"]["count"] == 1
        assert probe["summary"]["sources"]["conversation"]["count"] == 0
        assert probe["summary"]["match_quality"] == "mid"
        assert probe["response_fields"] == ["agent_hint", "match_quality", "results", "token_savings"]
        assert (await handoff.seed())["stored"] == 2
        for case in handoff.CASES:
            result = await handoff.replay(case, live=True)
            assert result["route"] == "RECALL" and result["recovery_verified"]
            assert result["native"]["conversation"] == result["native"]["artifact"] == "saved"
    assert len(turns) == len(artifacts) == 4
    assert [turn["route"] for turn in turns] == ["VERIFY", "VERIFY", "RECALL", "RECALL"]
