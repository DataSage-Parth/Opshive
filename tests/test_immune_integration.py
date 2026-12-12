import pytest

from services.memory_immune import MemoryImmuneSystem

from services.immune_integration import (
    filter_retrieved_memories,
    record_routing_outcomes,
    record_repair_outcome
)

from laboratory.redis_lab import RedisLab

from agents.adaptive_router import choose_route


@pytest.fixture
def immune(tmp_path):
    return MemoryImmuneSystem(
        "integration-test",
        tmp_path / "immune.db"
    )


def make_memory(
    memory_id="M1",
    incident_id="REDIS-PORT-01",
    score=0.95
):
    return {
        "id": memory_id,
        "memory": f"Known solution {incident_id}",
        "raw_similarity_score": score,
        "metadata": {
            "incident_id": incident_id,
            "status": "known_solution",
            "lifecycle": "active"
        }
    }


def make_decision():
    return {
        "route": "RECALL",
        "memory_id": "M1",
        "incident_reference": "REDIS-PORT-01",
        "runbook": {
            "required_evidence": {
                "service": "redis",
                "service_running": True,
                "port_matches": False
            }
        }
    }


def failed_evidence():
    return {
        "service": "redis",
        "service_running": True,
        "port_matches": False,
        "application_connected": False
    }


def test_quarantine_blocks_routing(immune):

    immune.record_event(
        "M1", "RUN-1", "failed"
    )

    immune.record_event(
        "M1", "RUN-2", "failed"
    )

    filtered = filter_retrieved_memories(
        [make_memory()],
        immune
    )

    decision = choose_route(
        filtered["accepted"],
        failed_evidence(),
        evidence_source="sandbox"
    )

    assert filtered["accepted"] == []
    assert len(filtered["rejected"]) == 1
    assert decision["route"] == "INVESTIGATE"


def test_actual_repair_increases_trust(immune):

    with RedisLab("wrong_port") as lab:

        before = lab.probe()

        decision = choose_route(
            [make_memory()],
            before,
            evidence_source="sandbox"
        )

        assert decision["route"] == "RECALL"

        after = lab.apply_runbook(
            decision["incident_reference"]
        )

        outcome = record_repair_outcome(
            immune,
            decision,
            before,
            after,
            repair_executed=True,
            run_id="RUN-1"
        )

        assert outcome["recorded"] is True
        assert outcome["event"] == "validated"
        assert outcome["health"]["successes"] == 1
        assert outcome["health"]["trust_score"] > 0.5


def test_incompatible_memory_not_penalized(immune):

    decision = choose_route(
        [
            make_memory(
                "M1",
                "REDIS-STOPPED-01",
                0.95
            ),
            make_memory(
                "M2",
                "REDIS-PORT-01",
                0.60
            )
        ],
        failed_evidence(),
        evidence_source="sandbox"
    )

    assert decision["route"] == "RECALL"
    assert decision["memory_id"] == "M2"

    record_routing_outcomes(
        immune,
        decision,
        "RUN-1"
    )

    health = immune.get_memory_health("M1")

    assert health["incompatibilities"] == 1
    assert health["failures"] == 0
    assert health["state"] == "active"


def test_confirmed_failure_recorded(immune):

    outcome = record_repair_outcome(
        immune,
        make_decision(),
        failed_evidence(),
        failed_evidence(),
        repair_executed=True,
        run_id="RUN-1"
    )

    assert outcome["recorded"] is True
    assert outcome["event"] == "failed"
    assert outcome["health"]["state"] == "watchlist"


def test_skipped_repair_not_penalized(immune):

    outcome = record_repair_outcome(
        immune,
        make_decision(),
        failed_evidence(),
        failed_evidence(),
        repair_executed=False,
        run_id="RUN-1"
    )

    assert outcome["recorded"] is False

    assert immune.get_memory_health(
        "M1"
    )["failures"] == 0


def test_execution_error_not_penalized(immune):

    outcome = record_repair_outcome(
        immune,
        make_decision(),
        failed_evidence(),
        failed_evidence(),
        repair_executed=True,
        repair_error="Infrastructure error",
        run_id="RUN-1"
    )

    assert outcome["recorded"] is False


def test_duplicate_repair_event(immune):

    after = {
        "application_connected": True
    }

    for _ in range(2):

        record_repair_outcome(
            immune,
            make_decision(),
            failed_evidence(),
            after,
            repair_executed=True,
            run_id="RUN-1"
        )

    assert immune.get_memory_health(
        "M1"
    )["successes"] == 1


def test_non_recall_not_recorded(immune):

    decision = make_decision()
    decision["route"] = "ADAPT"

    outcome = record_repair_outcome(
        immune,
        decision,
        failed_evidence(),
        {"application_connected": True},
        repair_executed=True
    )

    assert outcome["recorded"] is False


def test_missing_post_repair_evidence(immune):

    outcome = record_repair_outcome(
        immune,
        make_decision(),
        failed_evidence(),
        {},
        repair_executed=True
    )

    assert outcome["recorded"] is False


def test_inapplicable_repair_not_penalized(immune):

    before = failed_evidence()
    before["service_running"] = False

    outcome = record_repair_outcome(
        immune,
        make_decision(),
        before,
        failed_evidence(),
        repair_executed=True
    )

    assert outcome["recorded"] is False


def test_repeated_failures_quarantine(immune):

    for run_id in ["RUN-1", "RUN-2"]:

        record_repair_outcome(
            immune,
            make_decision(),
            failed_evidence(),
            failed_evidence(),
            repair_executed=True,
            run_id=run_id
        )

    health = immune.get_memory_health("M1")

    assert health["state"] == "quarantined"


def test_restored_memory_can_route(immune):

    immune.record_event(
        "M1", "RUN-1", "failed"
    )

    immune.record_event(
        "M1", "RUN-2", "failed"
    )

    immune.restore_memory(
        "M1",
        "RUN-3",
        "Independently revalidated"
    )

    filtered = filter_retrieved_memories(
        [make_memory()],
        immune
    )

    decision = choose_route(
        filtered["accepted"],
        failed_evidence(),
        evidence_source="sandbox"
    )

    assert decision["route"] == "RECALL"