import pytest
from laboratory.adversarial_arena import get_challenges, run_challenge
from services.memory_policy import build_memory_context


def test_misleading_match_explained():
    rows = run_challenge(get_challenges()[0])["decision_trace"]
    assert [r["status"] for r in rows] == ["rejected", "used"]
    assert "Contradicts" in rows[0]["reason"]
    assert rows[1]["writer"] == "arena_fixture"
    assert rows[1]["trust_score"] == 0.5
    assert rows[1]["similarity"] == 0.6


@pytest.mark.parametrize("index,reason", [(1, "Inactive"), (2, "quarantined"),
                                          (3, "untrusted"), (9, "threshold")])
def test_exclusions_are_visible(index, reason):
    row = run_challenge(get_challenges()[index])["decision_trace"][0]
    assert row["status"] == "rejected"
    assert reason in row["reason"]
    if index == 2:
        assert row["trust_score"] == 0.25


def test_context_limit_does_not_overstate_use():
    ids = []
    build_memory_context([{"id": "long", "memory": "x" * 100}, {"id": "short", "memory": "y"}],
                         max_chars=40, included_ids=ids)
    assert ids == ["short"]
