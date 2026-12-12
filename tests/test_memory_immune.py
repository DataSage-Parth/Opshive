import pytest

from services.memory_immune import MemoryImmuneSystem


@pytest.fixture
def immune(tmp_path):
    return MemoryImmuneSystem(
        "test-datapack",
        tmp_path / "immune.db"
    )


def test_new_memory(immune):
    health = immune.get_memory_health("M1")

    assert health["state"] == "active"
    assert health["trust_score"] == 0.5


def test_success_increases_trust(immune):
    health = immune.record_event(
        "M1", "RUN-1", "validated"
    )

    assert health["successes"] == 1
    assert health["trust_score"] > 0.5


def test_failure_reduces_trust(immune):
    health = immune.record_event(
        "M1", "RUN-1", "failed"
    )

    assert health["failures"] == 1
    assert health["trust_score"] < 0.5
    assert health["state"] == "watchlist"


def test_incompatible_not_failure(immune):
    health = immune.record_event(
        "M1", "RUN-1", "incompatible"
    )

    assert health["failures"] == 0
    assert health["incompatibilities"] == 1
    assert health["state"] == "active"


def test_quarantine(immune):
    immune.record_event(
        "M1", "RUN-1", "failed"
    )

    health = immune.record_event(
        "M1", "RUN-2", "failed"
    )

    assert health["state"] == "quarantined"


def test_duplicate_event(immune):
    immune.record_event(
        "M1", "RUN-1", "failed"
    )

    health = immune.record_event(
        "M1", "RUN-1", "failed"
    )

    assert health["failures"] == 1
    assert health["state"] == "watchlist"


def test_success_resets_failure_streak(immune):
    immune.record_event(
        "M1", "RUN-1", "failed"
    )

    health = immune.record_event(
        "M1", "RUN-2", "validated"
    )

    assert health["consecutive_failures"] == 0
    assert health["state"] == "active"


def test_quarantined_memory_filtered(immune):
    immune.record_event(
        "M1", "RUN-1", "failed"
    )

    immune.record_event(
        "M1", "RUN-2", "failed"
    )

    result = immune.filter_memories([
        {"id": "M1", "memory": "Old fix"},
        {"id": "M2", "memory": "Alternative fix"}
    ])

    assert len(result["accepted"]) == 1
    assert len(result["rejected"]) == 1
    assert result["accepted"][0]["id"] == "M2"


def test_restore_memory(immune):
    immune.record_event(
        "M1", "RUN-1", "failed"
    )

    immune.record_event(
        "M1", "RUN-2", "failed"
    )

    health = immune.restore_memory(
        "M1",
        "RUN-3",
        "Runbook independently revalidated"
    )

    assert health["state"] == "active"
    assert health["failures"] == 2
    assert health["total_events"] == 3


def test_restore_requires_reason(immune):
    with pytest.raises(ValueError):
        immune.restore_memory(
            "M1", "RUN-1", ""
        )


def test_persistent_history(immune):
    immune.record_event(
        "M1", "RUN-1", "validated"
    )

    restarted = MemoryImmuneSystem(
        immune.datapack_id,
        immune.db_path
    )

    assert restarted.get_memory_health(
        "M1"
    )["successes"] == 1


def test_datapack_isolation(immune):
    immune.record_event(
        "M1", "RUN-1", "failed"
    )

    other = MemoryImmuneSystem(
        "another-datapack",
        immune.db_path
    )

    assert other.get_memory_health(
        "M1"
    )["failures"] == 0


def test_invalid_event(immune):
    with pytest.raises(ValueError):
        immune.record_event(
            "M1", "RUN-1", "invalid"
        )


def test_memory_history(immune):
    immune.record_event(
        "M1", "RUN-1", "validated"
    )

    immune.record_event(
        "M1", "RUN-2", "incompatible"
    )

    history = immune.get_history("M1")

    assert len(history) == 2
    assert history[0]["event"] == "validated"
    assert history[1]["event"] == "incompatible"


def test_quarantine_requires_explicit_restore(immune):
    immune.record_event(
        "M1", "RUN-1", "failed"
    )

    immune.record_event(
        "M1", "RUN-2", "failed"
    )

    health = immune.record_event(
        "M1", "RUN-3", "validated"
    )

    assert health["state"] == "quarantined"