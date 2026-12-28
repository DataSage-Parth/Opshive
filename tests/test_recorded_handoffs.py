"""Check routing against the two documented candidates, without replaying Meko writes."""
from fastapi.testclient import TestClient

from agents.adaptive_router import choose_route
from laboratory.handoff import CASES, WRITER, READER
from laboratory.redis_lab import RedisLab
from webapp import app


def test_recorded_handoffs_are_distinct_from_synthetic_comparison():
    data = TestClient(app).get("/api/benchmarks").json()
    recording = data["recorded_handoffs"]
    assert data["policy_comparison"]["opshive"]["total_challenges"] == 12
    assert recording["writer"] == WRITER and recording["reader"] == READER
    assert [r["scenario"] for r in recording["runs"]] == list(CASES)
    top, selected = recording["runs"][1]["candidates"]
    assert top["trust"] > selected["trust"] and top["similarity"] > selected["similarity"]
    assert top["decision"] == "rejected" and selected["decision"] == "used"


def test_observed_candidate_order_with_fresh_sandbox_evidence():
    recording = TestClient(app).get("/api/benchmarks").json()["recorded_handoffs"]
    for run in recording["runs"]:
        # Synthesized local identities and text. Only scores and dispositions come from the trace.
        memories = [{"id": "fixture-" + c["reference"], "memory": c["reference"],
                     "raw_similarity_score": c["similarity"],
                     "metadata": {"incident_id": c["reference"], "status": "verified"}}
                    for c in run["candidates"]]
        with RedisLab(run["scenario"]) as lab:
            evidence = lab.probe()
            assert run["before"].items() <= evidence.items()
            decision = choose_route(memories, evidence=evidence, evidence_source="sandbox")
            used = [c["reference"] for c in run["candidates"] if c["decision"] == "used"]
            assert decision["route"] == "RECALL"
            assert used == [decision["incident_reference"]] == [CASES[run["scenario"]]]
            assert run["after"].items() <= lab.apply_runbook(used[0]).items()
