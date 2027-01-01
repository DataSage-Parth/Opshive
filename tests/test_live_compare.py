import asyncio
import json
from pathlib import Path
from benchmarks.live_compare import build_plan, select_cases, summarize, execute, MODES

ROWS = json.loads((Path(__file__).resolve().parents[1] / "datasets/incidents.json").read_text(encoding="utf-8-sig"))


def test_selection_excludes_seeds():
    selected = select_cases(ROWS, 80, 42)
    assert len(selected) == 80
    assert len({r["incident_id"] for r in selected}) == 80
    assert all(r["split"] == "evaluation" for r in selected)


def test_selection_balances_families():
    assert len({r["family_id"] for r in select_cases(ROWS, 20, 42)}) == 20


def test_plan_is_reproducible_and_paired():
    plan = build_plan(ROWS, 3, 42)
    assert plan == build_plan(ROWS, 3, 42)
    assert all(set(row["modes"]) == set(MODES) for row in plan)


def test_empty_summary_does_not_invent_measurements():
    assert all(r["mean_wall_seconds"] is None and r["completed"] == 0
               for r in summarize([]).values())


def test_execution_never_passes_reference_answers(tmp_path):
    plan = build_plan(ROWS, 1, 42)
    received = []
    async def process(**kwargs):
        received.append(kwargs)
        return {"route": "INVESTIGATE", "metrics": {"llm_calls": 4, "total_tokens": 20},
                "diagnosis": {"diagnosis": {"response": "mock"}},
                "resolution": {"response": "mock"}, "verification": {"response": "mock"}}
    output = tmp_path / "records.jsonl"
    records = asyncio.run(execute(ROWS, plan, "test", output, process))
    assert len(records) == 3
    assert all(set(r) == {"incident", "mode", "evidence", "evidence_source", "immune_system"} for r in received)
    assert len(output.read_text().splitlines()) == 3
    assert all(r["quality_review"] == "pending" for r in summarize(records).values())


def test_execution_stops_on_error(tmp_path):
    async def process(**kwargs):
        raise RuntimeError("test failure")
    records = asyncio.run(execute(ROWS, build_plan(ROWS, 2, 42), "test", tmp_path / "records.jsonl", process))
    assert len(records) == 1
    assert records[0]["status"] == "error"


def test_preflight_only_exposes_counts(monkeypatch, tmp_path):
    from benchmarks.live_compare import preflight
    from datasets import seed_meko
    pack = "00000000-0000-4000-8000-000000000001"
    checkpoint = tmp_path / "checkpoint.json"
    monkeypatch.setattr(seed_meko, "CHECKPOINT", checkpoint)
    for key in ("GEMINI_API_KEY", "GEMINI_MODEL", "MEKO_MCP_URL", "MEKO_API_KEY"):
        monkeypatch.setenv(key, "private-setting")
    assert preflight(pack)["seed_checkpoint"] == "unavailable"
    entries = {r["incident_id"]: {"status": "verified_retrieval", "fingerprint": seed_meko.fingerprint(r)}
               for r in seed_meko.load_seeds()}
    checkpoint.write_text(json.dumps({pack: entries}), encoding="utf-8")
    result = preflight(pack)
    assert result["external_calls"] == 0 and not result["provider_quota_checked"]
    assert result["confirmed_seeds"] == result["verified_seeds"] == 20
    assert result["seed_checkpoint"] == "complete"
    assert pack not in str(result) and "private-setting" not in str(result)
    monkeypatch.setenv("MEKO_DEMO_DATAPACK_ID", pack)
    assert preflight(pack)["demo_pack_conflict"]


def test_check_never_starts_live_execution(monkeypatch, capsys):
    import sys
    from benchmarks import live_compare
    monkeypatch.setattr(sys, "argv", ["live_compare", "--check"])
    monkeypatch.setattr(live_compare, "execute", lambda *a: (_ for _ in ()).throw(AssertionError()))
    live_compare.main()
    assert '"external_calls": 0' in capsys.readouterr().out


def test_paired_report_excludes_partial_and_degraded_cases():
    from benchmarks.live_compare import paired_results
    def record(case, mode):
        return {"incident_id": case, "mode": mode, "status": "completed", "wall_seconds": 2,
                "metrics": {"llm_calls": 4, "total_tokens": 10}, "diagnosis": "private"}
    complete = [record("ok", m) for m in MODES]
    partial = [record("partial", "baseline")]
    degraded = [record("failed", m) for m in MODES]
    degraded[1]["memory_error"] = "failure"
    assert paired_results(partial + degraded)["by_mode"] == {}
    result = paired_results(complete + partial + degraded)
    assert result["paired_cases"] == 1 and result["excluded_cases"] == 2
    assert result["by_mode"]["adaptive"]["reported_tokens"] == 10
    assert "private" not in str(result)
