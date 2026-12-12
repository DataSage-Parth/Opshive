from services.memory_policy import (
    select_memories,
    memory_fingerprint,
    build_memory_context
)


def make_memory(
    text="Restart local Redis",
    score=0.8,
    status="verified",
    lifecycle="active"
):
    return {
        "id": memory_fingerprint(text),
        "memory": text,
        "raw_similarity_score": score,
        "agent_id": "test_agent",
        "metadata": {
            "status": status,
            "lifecycle": lifecycle,
            "incident_id": "TEST-001"
        }
    }


def test_relevant_memory():
    memories = [make_memory()]
    assert len(select_memories(memories)) == 1


def test_irrelevant_memory():
    memories = [make_memory(score=0.15)]
    assert select_memories(memories) == []


def test_unverified_memory():
    memories = [
        make_memory(status="unverified")
    ]

    assert select_memories(memories) == []


def test_outdated_memory():
    memories = [
        make_memory(lifecycle="outdated")
    ]

    assert select_memories(memories) == []


def test_superseded_memory():
    memories = [
        make_memory(lifecycle="superseded")
    ]

    assert select_memories(memories) == []


def test_duplicate_memory():
    memories = [
        make_memory("Restart local Redis"),
        make_memory("  restart LOCAL redis  ")
    ]

    assert len(select_memories(memories)) == 1


def test_memory_ranking():
    memories = [
        make_memory("Solution A", score=0.5),
        make_memory("Solution B", score=0.9)
    ]

    result = select_memories(memories)

    assert result[0]["memory"] == "Solution B"


def test_maximum_memories():
    memories = [
        make_memory(f"Solution {i}")
        for i in range(10)
    ]

    assert len(select_memories(memories)) == 3


def test_context_budget():
    memories = select_memories([
        make_memory("A" * 100),
        make_memory("B" * 5000)
    ])

    context = build_memory_context(memories)

    assert len(context) <= 3000
    assert "A" * 100 in context
    assert "B" * 5000 not in context


def test_empty_memory():
    assert select_memories([]) == []
    assert build_memory_context([]) == ""


def test_fingerprint_consistency():
    assert memory_fingerprint(
        "Restart Redis"
    ) == memory_fingerprint(
        "  restart   redis "
    )