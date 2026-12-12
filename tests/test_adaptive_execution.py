import asyncio

from unittest.mock import AsyncMock, patch

from agents import orchestrator


def mock_response(*args, **kwargs):
    return {
        "response": "Mock technical response",
        "model": "mock-model",
        "input_tokens": 10,
        "output_tokens": 10,
        "total_tokens": 20,
        "execution_time": 0.01
    }


def mock_memory(score=0.95):
    return {
        "id": "test-memory",
        "memory": "Start the stopped Redis service.",
        "raw_similarity_score": score,
        "metadata": {
            "incident_id": "REDIS-STOPPED-01",
            "status": "known_solution",
            "lifecycle": "active"
        }
    }


def execute(
    mode="adaptive",
    memories=None,
    evidence=None,
    evidence_source="unverified"
):
    with patch.object(
        orchestrator,
        "create_conversation",
        new_callable=AsyncMock
    ) as conversation, patch.object(
        orchestrator,
        "search_memory",
        new_callable=AsyncMock
    ) as search, patch.object(
        orchestrator,
        "triage_incident",
        side_effect=mock_response
    ) as triage, patch.object(
        orchestrator,
        "diagnose_incident",
        new_callable=AsyncMock
    ) as diagnosis, patch.object(
        orchestrator,
        "resolve_incident",
        side_effect=mock_response
    ) as resolution, patch.object(
        orchestrator,
        "verify_resolution",
        side_effect=mock_response
    ) as verification:

        conversation.return_value = "test-conversation"

        search.return_value = {
            "results": memories or []
        }

        diagnosis.return_value = {
            "diagnosis": mock_response(),
            "conversation_id": "test-conversation",
            "memories": []
        }

        result = asyncio.run(
            orchestrator.process_incident(
                incident="Redis connection refused",
                mode=mode,
                evidence=evidence,
                evidence_source=evidence_source
            )
        )

        actual_calls = (
            triage.call_count
            + diagnosis.await_count
            + resolution.call_count
            + verification.call_count
        )

        assert result["metrics"]["llm_calls"] == actual_calls

        if mode == "baseline":
            conversation.assert_not_awaited()
            search.assert_not_awaited()

        return result


def test_recall_execution():
    result = execute(
        memories=[mock_memory()],
        evidence={
            "service": "redis",
            "service_running": False,
            "port_matches": True
        },
        evidence_source="sandbox"
    )

    assert result["route"] == "RECALL"
    assert result["metrics"]["llm_calls"] == 0
    assert result["metrics"]["total_tokens"] == 0


def test_adapt_execution():
    result = execute(
        memories=[mock_memory(0.75)]
    )

    assert result["route"] == "ADAPT"
    assert result["metrics"]["llm_calls"] == 2


def test_investigate_execution():
    result = execute()

    assert result["route"] == "INVESTIGATE"
    assert result["metrics"]["llm_calls"] == 4


def test_baseline_execution():
    result = execute(
        mode="baseline"
    )

    assert result["metrics"]["llm_calls"] == 4


def test_memory_mode():
    result = execute(
        mode="memory",
        memories=[mock_memory()]
    )

    assert result["route"] == "INVESTIGATE"
    assert result["metrics"]["llm_calls"] == 4


def test_unverified_evidence():
    result = execute(
        memories=[mock_memory()],
        evidence={
            "service": "redis",
            "service_running": False,
            "port_matches": True
        }
    )

    assert result["route"] != "RECALL"


def test_execution_trace():
    result = execute()

    events = [
        item["event"]
        for item in result["execution_trace"]
    ]

    assert "incident_received" in events
    assert "route_selected" in events
    assert "execution_completed" in events


def test_calls_saved():
    result = execute(
        memories=[mock_memory(0.75)]
    )

    assert result["metrics"]["llm_calls_saved"] == 2