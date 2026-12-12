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
