from agents.adaptive_router import choose_route


def make_memory(
    incident_id,
    score=0.85,
    lifecycle="active",
    status="known_solution"
):
    return {
        "id": incident_id,
        "memory": f"Historical solution {incident_id}",
        "raw_similarity_score": score,
        "metadata": {
            "incident_id": incident_id,
            "status": status,
            "lifecycle": lifecycle
        }
    }


def wrong_port_evidence():
    return {
        "service": "redis",
        "service_running": True,
        "port_matches": False,
        "application_connected": False
    }


def test_evidence_overrides_similarity():
    memories = [
        make_memory("REDIS-STOPPED-01", 0.95),
        make_memory("REDIS-PORT-01", 0.55)
    ]

    result = choose_route(
        memories,
        wrong_port_evidence(),
        evidence_source="sandbox"
    )

    assert result["route"] == "RECALL"
    assert result["incident_reference"] == "REDIS-PORT-01"
    assert result["planned_llm_calls"] == 0


def test_rejected_memory_trace():
    memories = [
        make_memory("REDIS-STOPPED-01", 0.95),
        make_memory("REDIS-PORT-01", 0.65)
    ]

    result = choose_route(
        memories,
        wrong_port_evidence(),
        evidence_source="sandbox"
    )

    evaluations = result["memory_evaluations"]

    assert evaluations[0]["status"] == "rejected"
    assert evaluations[1]["status"] == "matched"


def test_outdated_matching_memory():
    memories = [
        make_memory(
            "REDIS-PORT-01",
            lifecycle="outdated"
        )
    ]

    result = choose_route(
        memories,
        wrong_port_evidence(),
        evidence_source="sandbox"
    )

    assert result["route"] != "RECALL"


def test_low_similarity_rejected():
    result = choose_route(
        [make_memory("REDIS-PORT-01", 0.20)],
        wrong_port_evidence(),
        evidence_source="sandbox"
    )

    assert result["route"] != "RECALL"


def test_untrusted_evidence_cannot_trigger_recall():
    result = choose_route(
        [make_memory("REDIS-PORT-01", 0.95)],
        wrong_port_evidence(),
        evidence_source="user"
    )

    assert result["route"] != "RECALL"


def test_healthy_application_cannot_trigger_recall():
    evidence = wrong_port_evidence()
    evidence["application_connected"] = True

    result = choose_route(
        [make_memory("REDIS-PORT-01")],
        evidence,
        evidence_source="sandbox"
    )

    assert result["route"] != "RECALL"


def test_no_applicable_runbook():
    result = choose_route(
        [make_memory("UNKNOWN-01", 0.99)],
        wrong_port_evidence(),
        evidence_source="sandbox"
    )

    assert result["route"] != "RECALL"


def test_wrong_memory_only():
    result = choose_route(
        [make_memory("REDIS-STOPPED-01", 0.99)],
        wrong_port_evidence(),
        evidence_source="sandbox"
    )

    assert result["route"] == "INVESTIGATE"