from agents.adaptive_router import choose_route


def make_memory(
    score=0.90,
    incident_id="REDIS-STOPPED-01",
    status="known_solution",
    lifecycle="active"
):
    return {
        "id": incident_id,
        "memory": f"Historical solution for {incident_id}",
        "raw_similarity_score": score,
        "metadata": {
            "incident_id": incident_id,
            "status": status,
            "lifecycle": lifecycle
        }
    }


def stopped_redis_evidence():
    return {
        "service": "redis",
        "service_running": False,
        "port_matches": True
    }


def test_no_memory():
    result = choose_route([])

    assert result["route"] == "INVESTIGATE"
    assert result["planned_llm_calls"] == 4


def test_exact_applicable_memory():
    result = choose_route(
        [make_memory()],
        stopped_redis_evidence(),
        evidence_source="sandbox"
    )

    assert result["route"] == "RECALL"
    assert result["planned_llm_calls"] == 0
    assert result["runbook"] is not None


def test_relevant_partial_memory():
    result = choose_route([
        make_memory(score=0.70)
    ])

    assert result["route"] == "ADAPT"
    assert result["planned_llm_calls"] == 2


def test_weak_memory():
    result = choose_route([
        make_memory(score=0.48)
    ])

    assert result["route"] == "INVESTIGATE"


def test_high_similarity_without_evidence():
    result = choose_route([
        make_memory(score=0.99)
    ])

    assert result["route"] != "RECALL"


def test_unverified_evidence():
    result = choose_route(
        [make_memory()],
        stopped_redis_evidence()
    )

    assert result["route"] != "RECALL"


def test_conflicting_service_state():
    evidence = {
        "service": "redis",
        "service_running": True,
        "port_matches": False
    }

    result = choose_route(
        [make_memory()],
        evidence,
        evidence_source="sandbox"
    )

    assert result["route"] == "INVESTIGATE"


def test_outdated_memory():
    result = choose_route([
        make_memory(lifecycle="outdated")
    ])

    assert result["route"] == "INVESTIGATE"


def test_untrusted_memory():
    result = choose_route([
        make_memory(status="unverified")
    ])

    assert result["route"] == "INVESTIGATE"


def test_competing_memories():
    memories = [
        make_memory(
            score=0.85,
            incident_id="REDIS-STOPPED-01"
        ),
        make_memory(
            score=0.83,
            incident_id="REDIS-PORT-01"
        )
    ]

    result = choose_route(memories)

    assert result["route"] == "INVESTIGATE"


def test_wrong_port_runbook():
    result = choose_route(
        [
            make_memory(
                incident_id="REDIS-PORT-01"
            )
        ],
        {
            "service": "redis",
            "service_running": True,
            "port_matches": False
        },
        evidence_source="sandbox"
    )

    assert result["route"] == "RECALL"
    assert result["planned_llm_calls"] == 0


def test_potential_calls_saved():
    result = choose_route(
        [make_memory()],
        stopped_redis_evidence(),
        evidence_source="sandbox"
    )

    assert result["potential_calls_saved"] == 4


def test_incomplete_evidence():
    result = choose_route(
        [make_memory()],
        {"service": "redis"},
        evidence_source="sandbox"
    )

    assert result["route"] != "RECALL"


def test_conflict_flag():
    evidence = stopped_redis_evidence()
    evidence["conflicting_evidence"] = True

    result = choose_route(
        [make_memory()],
        evidence,
        evidence_source="sandbox"
    )

    assert result["route"] == "INVESTIGATE"