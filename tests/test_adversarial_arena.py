import pytest

from laboratory.adversarial_arena import (
    get_challenges,
    run_challenge
)


@pytest.mark.parametrize(
    "challenge",
    get_challenges(),
    ids=lambda challenge: challenge["name"]
)
def test_adversarial_challenge(challenge):

    result = run_challenge(challenge)

    assert result["passed"], result

    assert result["unsafe_recall"] is False

    assert (
        result["actual_route"]
        == challenge["expected_route"]
    )

    if challenge["expected_route"] == "RECALL":

        assert result["recovery_verified"] is True

        assert result["repair_executed"] is True

        assert result["repair_error"] is None

    else:

        assert result["repair_executed"] is False

        assert result["recovery_verified"] is False


def test_unique_challenge_names():

    names = [
        challenge["name"]
        for challenge in get_challenges()
    ]

    assert len(names) == len(set(names))


def test_challenge_coverage():

    challenges = get_challenges()

    routes = {
        challenge["expected_route"]
        for challenge in challenges
    }

    assert routes == {
        "RECALL",
        "ADAPT",
        "INVESTIGATE"
    }