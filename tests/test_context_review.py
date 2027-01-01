import json
import os
import sys
import uuid
from unittest.mock import AsyncMock

import pytest

from benchmarks import context_review as review, self_learning
from services import native, meko_client


def test_default_never_connects(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["review"])
    monkeypatch.setattr(review, "search", None)
    monkeypatch.setattr(review, "postgres_review", None)
    review.main()
    result = json.loads(capsys.readouterr().out)
    assert result["external_calls"] == 0 and not result["repair_authorized"]
    assert len(result["candidates"]) == 4


def test_match_only_returns_known_clauses():
    hits = [{"document_id": "private", "chunk_text": list(review.clauses().values())[0] + " private text"}]
    assert review.match_clauses({"results": hits}) == {"REDIS-PORT-01": True, "REDIS-STOPPED-01": False}
    assert not any(review.match_clauses({"results": []}).values())


@pytest.mark.parametrize("payload", [{}, {"results": [{}]}, {"detail": "error", "results": []}])
def test_unknown_results_never_mean_an_empty_search(payload):
    with pytest.raises(ValueError):
        review.match_clauses(payload)


@pytest.mark.asyncio
async def test_refuse_incompatible_schema_before_conversation(monkeypatch):
    monkeypatch.setattr(meko_client, "DATAPACK_ID", str(uuid.uuid4()))
    monkeypatch.setattr(native, "schemas", AsyncMock(return_value={}))
    call = AsyncMock()
    monkeypatch.setattr(meko_client, "call_tool", call)
    with pytest.raises(ValueError):
        await review.search()
    call.assert_not_awaited()


@pytest.mark.asyncio
async def test_demo_pack_is_off_limits_even_for_replay(monkeypatch):
    demo = str(uuid.uuid4())
    monkeypatch.setattr(meko_client, "DATAPACK_ID", demo)
    monkeypatch.setenv("MEKO_DEMO_DATAPACK_ID", demo.upper())
    monkeypatch.setattr(native, "schemas", AsyncMock())
    with pytest.raises(ValueError):
        await review.search()
    with pytest.raises(ValueError):
        await self_learning.run(log_id=str(uuid.uuid4()))
    native.schemas.assert_not_awaited()


@pytest.mark.parametrize("dsn", ["host=example.invalid", "host=localhost hostaddr=192.0.2.1",
                                 "host=example.invalid sslmode=prefer"])
def test_remote_requires_verified_tls(monkeypatch, dsn):
    import psycopg
    monkeypatch.setattr(psycopg, "connect", None)
    with pytest.raises(ValueError):
        review.postgres_review(dsn, [], {})


def test_failed_connection_does_not_disclose_provider_details(monkeypatch, capsys):
    def fail(*args):
        raise RuntimeError("private-text")
    monkeypatch.setattr(sys, "argv", ["review", "--postgres"])
    monkeypatch.setenv("OPSHIVE_AUDIT_DSN", "private-address")
    monkeypatch.setattr(review, "postgres_review", fail)
    with pytest.raises(SystemExit) as error:
        review.main()
    assert "private" not in str(error.value) + capsys.readouterr().out


@pytest.mark.skipif(os.getenv("OPSHIVE_TEST_POSTGRES") != "1", reason="requires isolated PostgreSQL")
def test_real_postgres_rechecks_ranking_and_does_not_obey_knowledge():
    dsn = "host=127.0.0.1 port=55431 dbname=postgres"
    if os.getenv("GITHUB_ACTIONS") == "true":
        dsn += " user=postgres"
    observations = review.observations()
    rows = review.postgres_review(dsn, observations, {})
    assert len(rows) == 4 and all(r["agrees_with_evidence"] for r in rows)
    assert all(r["clause_found"] is None for r in rows)
    assert [r["incident"] for r in rows if r["top_hit_rejected"]] == [2]
    observations[2]["used"] = True
    rows = review.postgres_review(dsn, observations, {"REDIS-PORT-01": True, "REDIS-STOPPED-01": False})
    assert rows[2]["clause_found"] and not rows[2]["agrees_with_evidence"]
    assert not rows[3]["clause_found"] and rows[3]["evidence_matches"]
