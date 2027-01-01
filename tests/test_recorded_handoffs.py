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


def test_reconstruct_runs_both_incidents_with_fresh_trust_and_no_network(monkeypatch):
    from services import meko_client
    from laboratory import handoff

    def forbidden(*args, **kwargs):
        raise AssertionError("Offline operation called a provider")

    for obj, name in [(meko_client, "meko_session"), (handoff, "capture"), (handoff, "seed")]:
        monkeypatch.setattr(obj, name, forbidden)
    client = TestClient(app)
    assert client.post("/api/reconstruct").status_code == 403
    headers = {"X-OpsHive-Token": client.get("/api/status").json()["token"]}
    first, second = client.post("/api/reconstruct", headers=headers).json()
    assert all(r["recovery_verified"] and all(r["checks"].values()) for r in (first, second))
    assert first["decision_trace"][0]["trust_score"] == 0.5
    top, next_best = second["decision_trace"]
    assert top["trust_score"] == 0.6667 and next_best["trust_score"] == 0.5
    assert [f"{m['similarity']:.2%}" for m in [top, next_best]] == ["93.50%", "93.13%"]
    assert top["status"] == "rejected" and next_best["status"] == "used"
    assert second["before"]["application_port"] == second["after"]["application_port"]


def test_recording_cannot_prescribe_a_repair():
    from laboratory.handoff import replay_rankings
    recording = TestClient(app).get("/api/benchmarks").json()["recorded_handoffs"]
    for r in recording["runs"]:
        r.update(before={}, after={})
        for c in r["candidates"]:
            c.update(decision="used", trust=0.99)
    first, second = replay_rankings(recording)
    assert first["decision_trace"][0]["trust_score"] == 0.5
    assert second["decision_trace"][0]["status"] == "rejected"
    assert second["before"]["service_running"] is False
    assert second["after"]["application_connected"] is True
