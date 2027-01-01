"""Two isolated Redis faults. Only the reader can select a returned memory."""
import json
import os
import tempfile
import time
import uuid
from pathlib import Path

from agents.adaptive_router import RUNBOOKS, choose_route, matches_evidence
from laboratory.redis_lab import RedisLab
from services import native
from services.capture import capture
from services.decision_trace import explain
from services.immune_integration import filter_retrieved_memories, record_repair_outcome
from services.meko_client import memory_rows
from services.memory_immune import MemoryImmuneSystem

WRITER = "opshive_lab_verifier"
READER = "opshive_router"
CASES = {"wrong_port": "REDIS-PORT-01", "service_stopped": "REDIS-STOPPED-01"}
RECEIPTS = Path(__file__).resolve().parents[1] / "benchmarks" / "live_results"


def demo_pack():
    pack = str(uuid.UUID(os.environ["MEKO_DEMO_DATAPACK_ID"]))
    if pack == str(uuid.UUID(os.environ["MEKO_DATAPACK_ID"])):
        raise ValueError("Choose a separate synthetic datapack")
    return pack


def receipt_path(pack):
    return RECEIPTS / ("handoff-" + pack + ".json")


def verify_fixture(scenario):
    reference = CASES[scenario]
    book = RUNBOOKS[reference[:-3]]
    with RedisLab(scenario) as lab:
        before = lab.probe()
        if before["application_connected"] is not False or not matches_evidence(book["required_evidence"], before):
            raise ValueError("Fault injection failed")
        incident = lab.describe_incident()
        lab.apply_runbook(reference)
        after = lab.probe()
        if after["application_connected"] is not True:
            raise ValueError("Initial recovery failed")
    return {"text": f"{incident} {book['root_cause']} {book['resolution']} PONG verified.",
            "before": before, "after": after,
            "metadata": {"incident_id": reference, "status": "verified", "lifecycle": "active",
                         "handoff_id": uuid.uuid4().hex, "source": "opshive_synthetic_lab"}}


async def conversation(catalog, pack, agent):
    data = await native.invoke(catalog, "conversation_create", agent_id=agent,
                               title="OpsHive synthetic Redis handoff", datapack_id=pack)
    cid = data.get("id") or data.get("conversation_id")
    if not isinstance(cid, str) or not cid:
        raise ValueError("Missing conversation identity")
    return cid


async def seed():
    pack = demo_pack()
    path = receipt_path(pack)
    if path.exists():
        raise FileExistsError("Inspect existing receipts before another write")
    catalog = await native.schemas()
    fixtures = {case: verify_fixture(case) for case in CASES}
    # Preflight all schemas before creating anything remotely.
    for tool, fields in (("memory_add", dict(text="probe", metadata="{}")),
                         ("memory_search", dict(query="probe", limit=5))):
        native.arguments(catalog, tool, datapack_id=pack, conversation_id=str(uuid.uuid4()),
                         agent_id=WRITER if tool == "memory_add" else READER, **fields)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as output:
        output.write("{}")
    cid = await conversation(catalog, pack, WRITER)
    receipts = {}
    captures = {}
    for case, fixture in fixtures.items():
        result = await native.invoke(catalog, "memory_add", text=fixture["text"],
                                     metadata=json.dumps(fixture["metadata"]), conversation_id=cid,
                                     datapack_id=pack, agent_id=WRITER)
        entries = result.get("results")
        if not isinstance(entries, list) or len(entries) != 1 or entries[0].get("event") != "ADD":
            raise ValueError("No unique new memory confirmed")
        mid = entries[0].get("id")
        if not isinstance(mid, str) or not mid or any(r["id"] == mid for r in receipts.values()):
            raise ValueError("Missing or duplicate identity")
        receipts[case] = dict(id=mid, metadata=fixture["metadata"], conversation_id=cid)
        path.write_text(json.dumps(receipts), encoding="utf-8")
        writer_report = {"run_id": fixture["metadata"]["handoff_id"], "scenario": case,
                         "route": "VERIFY", "reason": "Local runbook verified by PONG",
                         "repair_executed": True, "recovery_verified": True,
                         "before": fixture["before"], "after": fixture["after"],
                         "decision_trace": [{"memory_id": mid, "status": "stored", "reason": "Verified fix"}]}
        captures[case] = await capture(writer_report, cid, agent=WRITER, pack=pack, catalog=catalog)
    return {"writer": WRITER, "stored": len(receipts), "cases": list(receipts), "native": captures}


def verify_reader(lab, case, receipt, rows, immune, run_id):
    before = lab.probe()
    filtered = filter_retrieved_memories(rows, immune)
    decision = choose_route(filtered["accepted"], evidence=before, evidence_source="sandbox")
    matches = [r for r in rows if r.get("id") == receipt["id"]]
    match = matches[0] if len(matches) == 1 else {}
    meta = match.get("metadata", {})
    expected = receipt["metadata"]
    checks = {
        "unique_memory_id": len(matches) == 1,
        "writer": match.get("agent_id") == WRITER,
        "incident_id": meta.get("incident_id") == expected["incident_id"] == CASES[case],
        "status": meta.get("status") == expected["status"] == "verified",
        "lifecycle": meta.get("lifecycle") == "active",
        "handoff_id": bool(expected["handoff_id"]) and meta.get("handoff_id") == expected["handoff_id"],
        "source": meta.get("source") == "opshive_synthetic_lab",
        "selected": decision["route"] == "RECALL" and decision["memory_id"] == receipt["id"]
                    and decision["incident_reference"] == CASES[case],
    }
    execute = all(checks.values()) and before["application_connected"] is False
    if execute:
        lab.apply_runbook(decision["incident_reference"])
    after = lab.probe()
    outcome = record_repair_outcome(immune, decision, before, after, execute, run_id=run_id)
    return {"run_id": run_id, "scenario": case, "writer": WRITER, "reader": READER,
            "decision_trace": explain(rows, filtered, decision, withheld=not execute),
            "checks": checks, "memory_id": receipt["id"], "route": decision["route"],
            "reason": decision["reason"], "memory_evaluations": decision["memory_evaluations"],
            "repair_executed": execute, "recovery_verified": execute and after["application_connected"] is True,
            "before": before, "after": after, "immune_outcome": outcome,
            "metrics": {"llm_calls": 0, "total_tokens": 0}}


async def replay(case, *, live=False):
    start = time.perf_counter()
    run_id = str(uuid.uuid4())
    if live:
        pack = demo_pack()
        receipt = json.loads(receipt_path(pack).read_text(encoding="utf-8"))[case]
        catalog = await native.schemas()
        cid = await conversation(catalog, pack, READER)
        if cid == receipt["conversation_id"]:
            raise ValueError("Expected a fresh reader conversation")
    else:
        fixture = verify_fixture(case)
        receipt = {"id": "fixture-" + case, "metadata": fixture["metadata"]}
    with RedisLab(case) as lab:
        if live:
            result = await native.invoke(catalog, "memory_search", query=lab.describe_incident(),
                                         datapack_id=pack, conversation_id=cid, agent_id=READER, limit=5)
            report = verify_reader(lab, case, receipt, memory_rows(result), MemoryImmuneSystem(pack), run_id)
        else:
            rows = [{**receipt, "memory": fixture["text"], "agent_id": WRITER, "score": 0.9}]
            with tempfile.TemporaryDirectory() as directory:
                immune = MemoryImmuneSystem("offline", Path(directory) / "test.db")
                report = verify_reader(lab, case, receipt, rows, immune, run_id)
    if live:
        report["native"] = await capture(report, cid, pack=pack, catalog=catalog)
    report["source"] = "Meko" if live else "Offline simulation"
    report["elapsed_seconds"] = round(time.perf_counter() - start, 3)
    return report


def replay_rankings(recording):
    """Rebuild the two candidate rankings, never the live credentials or receipts."""
    runs = recording["runs"]
    if [r["scenario"] for r in runs] != list(CASES):
        raise ValueError("Unexpected recording")
    # Local fixtures get fresh identities. No cloud operation or stored receipt.
    fixtures = {}
    for case, reference in CASES.items():
        item = verify_fixture(case)
        fixtures[reference] = {"id": "offline-" + case, "agent_id": WRITER,
                               "metadata": item["metadata"], "memory": item["text"]}
    reports = []
    with tempfile.TemporaryDirectory() as directory:
        immune = MemoryImmuneSystem("offline", Path(directory) / "history.db")
        for run in runs:
            case = run["scenario"]
            candidates = run["candidates"]
            if len(candidates) != 2 or {c["reference"] for c in candidates} != set(fixtures):
                raise ValueError("Unexpected candidates")
            rows = [{**fixtures[c["reference"]], "raw_similarity_score": c["similarity"]}
                    for c in candidates]
            # Decisions, prior trust and before/after readings are deliberately ignored.
            with RedisLab(case) as lab:
                result = verify_reader(lab, case, fixtures[CASES[case]], rows, immune, str(uuid.uuid4()))
            result["source"] = "Offline reconstruction"
            reports.append(result)
    return reports
