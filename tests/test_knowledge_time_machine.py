import pytest

from services.memory_immune import MemoryImmuneSystem

from services.knowledge_time_machine import (
    KnowledgeTimeMachine
)


@pytest.fixture
def machine(tmp_path):
    immune = MemoryImmuneSystem(
        "test-datapack",
        tmp_path / "immune.db"
    )

    return KnowledgeTimeMachine(immune)


def test_initial_state(machine):
    result = machine.get_timeline("M1")

    assert result["total_events"] == 0
    assert len(result["timeline"]) == 1

    health = result["timeline"][0]["health"]

    assert health["trust_score"] == 0.5
    assert health["state"] == "active"


def test_successful_event(machine):
    machine.immune.record_event(
        "M1", "R1", "validated"
    )

    snapshot = machine.get_snapshot("M1", 1)

    assert snapshot["health"]["successes"] == 1
    assert snapshot["health"]["trust_score"] == 0.6667


def test_historical_failure(machine):
    machine.immune.record_event(
        "M1", "R1", "failed"
    )

    snapshot = machine.get_snapshot("M1", 1)

    assert snapshot["health"]["state"] == "watchlist"


def test_quarantine_history(machine):
    machine.immune.record_event(
        "M1", "R1", "failed"
    )

    machine.immune.record_event(
        "M1", "R2", "failed"
    )

    assert machine.get_snapshot(
        "M1", 1
    )["health"]["state"] == "watchlist"

    assert machine.get_snapshot(
        "M1", 2
    )["health"]["state"] == "quarantined"


def test_restoration_history(machine):
    machine.immune.record_event(
        "M1", "R1", "failed"
    )

    machine.immune.record_event(
        "M1", "R2", "failed"
    )

    machine.immune.restore_memory(
        "M1",
        "R3",
        "Independent revalidation"
    )

    assert machine.get_snapshot(
        "M1", 2
    )["health"]["state"] == "quarantined"

    assert machine.get_snapshot(
        "M1", 3
    )["health"]["state"] == "active"


def test_snapshot_comparison(machine):
    machine.immune.record_event(
        "M1", "R1", "validated"
    )

    result = machine.compare_snapshots(
        "M1", 0, 1
    )

    assert result["trust_change"] == 0.1667
    assert result["success_change"] == 1
    assert result["failure_change"] == 0


def test_incompatible_memory_history(machine):
    machine.immune.record_event(
        "M1", "R1", "incompatible"
    )

    snapshot = machine.get_snapshot("M1", 1)

    assert snapshot["health"]["failures"] == 0
    assert snapshot["health"]["incompatibilities"] == 1
    assert snapshot["health"]["trust_score"] == 0.5


def test_invalid_position(machine):
    with pytest.raises(ValueError):
        machine.get_snapshot("M1", 99)


def test_negative_position(machine):
    with pytest.raises(ValueError):
        machine.get_snapshot("M1", -1)


def test_invalid_position_type(machine):
    with pytest.raises(ValueError):
        machine.get_snapshot("M1", True)


def test_history_is_read_only(machine):
    machine.immune.record_event(
        "M1", "R1", "validated"
    )

    before = machine.immune.get_history("M1")

    machine.get_timeline("M1")
    machine.get_snapshot("M1", 0)
    machine.compare_snapshots("M1", 0, 1)

    after = machine.immune.get_history("M1")

    assert before == after


def test_current_state_consistency(machine):
    events = [
        "validated",
        "failed",
        "incompatible",
        "failed",
        "validated",
        "restored"
    ]

    for index, event in enumerate(events):
        machine.immune.record_event(
            "M1",
            f"R{index}",
            event,
            "Test event"
        )

        snapshot = machine.get_snapshot(
            "M1", index + 1
        )["health"]

        current = machine.immune.get_memory_health(
            "M1"
        )

        for key in snapshot:
            assert snapshot[key] == current[key]


def test_datapack_overview(machine):
    machine.immune.record_event(
        "M1", "R1", "validated"
    )

    machine.immune.record_event(
        "M2", "R2", "failed"
    )

    machine.immune.record_event(
        "M3", "R3", "failed"
    )

    machine.immune.record_event(
        "M3", "R4", "failed"
    )

    overview = machine.get_datapack_overview()

    assert overview["tracked_memories"] == 3
    assert overview["active"] == 1
    assert overview["watchlist"] == 1
    assert overview["quarantined"] == 1
    assert overview["total_failures"] == 3


def test_event_provenance(machine):
    machine.immune.record_event(
        "M1",
        "R1",
        "validated",
        "Connectivity restored"
    )

    snapshot = machine.get_snapshot("M1", 1)

    assert snapshot["run_id"] == "R1"
    assert snapshot["reason"] == "Connectivity restored"
    assert snapshot["timestamp"] is not None