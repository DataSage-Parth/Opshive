"""Opt-in, paired live evaluation of incident analysis, not automatic repair."""
import argparse
import asyncio
import hashlib
import json
import os
import random
import tempfile
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODES = ("baseline", "memory", "adaptive")


def select_cases(rows, count, seed):
    candidates = [r for r in rows if r["split"] == "evaluation"]
    if not 1 <= count <= len(candidates):
        raise ValueError("Invalid evaluation case count")
    if len({r["incident_id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate incident IDs")
    groups = {}
    for row in candidates:
        groups.setdefault(row["family_id"], []).append(row)
    rng = random.Random(seed)
    families = sorted(groups)
    rng.shuffle(families)
    for family in families:
        rng.shuffle(groups[family])
    selected = []
    while len(selected) < count:
        for family in families:
            if groups[family] and len(selected) < count:
                selected.append(groups[family].pop())
    return selected


def build_plan(rows, count, seed):
    rng = random.Random(seed)
    plan = []
    for row in select_cases(rows, count, seed):
        modes = list(MODES)
        rng.shuffle(modes)
        plan.append({"incident_id": row["incident_id"], "modes": modes})
    return plan


def summarize(records):
    result = {}
    for mode in MODES:
        rows = [r for r in records if r["mode"] == mode]
        ok = [r for r in rows if r["status"] == "completed"]
        metrics = [r["metrics"] for r in ok]
        result[mode] = {
            "attempted": len(rows),
            "completed": len(ok),
            "errors": len(rows) - len(ok),
            "memory_errors": sum(bool(r.get("memory_error")) for r in ok),
            "reported_agent_calls": sum(m["llm_calls"] for m in metrics),
            "reported_tokens": (sum(m["total_tokens"] for m in metrics)
                                if metrics and all(m.get("total_tokens") is not None for m in metrics) else None),
            "mean_wall_seconds": round(sum(r["wall_seconds"] for r in ok) / len(ok), 3) if ok else None,
            "quality_review": "pending"
        }
    return result


async def execute(rows, plan, datapack_id, output, process):
    from services.memory_immune import MemoryImmuneSystem
    by_id = {r["incident_id"]: r for r in rows}
    records = []
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        immune = MemoryImmuneSystem(datapack_id, Path(directory) / "immune.db")
        for item in plan:
            case = by_id[item["incident_id"]]
            for mode in item["modes"]:
                start = time.perf_counter()
                record = {"incident_id": item["incident_id"], "mode": mode}
                try:
                    answer = await process(incident=case["incident"], mode=mode,
                                           evidence=None, evidence_source="unverified",
                                           immune_system=immune)
                    record.update(status="completed", route=answer["route"],
                                  metrics=answer["metrics"], memory_error=answer.get("memory_error"),
                                  diagnosis=answer["diagnosis"]["diagnosis"]["response"],
                                  resolution=answer["resolution"]["response"],
                                  verification=answer["verification"]["response"])
                except Exception as error:
                    record.update(status="error", error_type=type(error).__name__)
                record["wall_seconds"] = round(time.perf_counter() - start, 3)
                records.append(record)
                with output.open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps(record) + "\n")
                print(item["incident_id"], mode, record["status"], flush=True)
                if record["status"] == "error" or record.get("memory_error"):
                    return records
    return records


def preflight(datapack_id):
    """Inspect local configuration only. A checkpoint cannot prove cloud state."""
    from datasets.seed_meko import load_seeds, load_checkpoint
    missing = [k for k in ("GEMINI_API_KEY", "GEMINI_MODEL", "MEKO_MCP_URL", "MEKO_API_KEY")
               if not os.getenv(k, "").strip() or os.getenv(k) == "dummy"]
    try:
        pack = str(uuid.UUID(datapack_id or ""))
    except ValueError:
        pack = None
        missing.append("MEKO_DATAPACK_ID")
    demo = os.getenv("MEKO_DEMO_DATAPACK_ID", "").strip()
    try:
        separate = not demo or str(uuid.UUID(demo)) != pack
    except ValueError:
        separate = False
    confirmed = verified = 0
    checkpoint = "unavailable"
    if pack:
        try:
            seeds = load_seeds()
            _, entries = load_checkpoint(pack, seeds)
            states = [entries.get(row["incident_id"], {}).get("status") for row in seeds]
            verified = states.count("verified_retrieval")
            confirmed = verified + states.count("stored")
            checkpoint = ("pending" if "pending" in states else "complete" if confirmed == len(seeds)
                          else "partial" if entries else "unavailable")
        except (ValueError, RuntimeError, OSError, KeyError, TypeError, AttributeError):
            checkpoint = "invalid"
    return {"missing_or_invalid_settings": missing, "demo_pack_conflict": not separate,
            "seed_checkpoint": checkpoint, "confirmed_seeds": confirmed,
            "verified_seeds": verified, "provider_quota_checked": False,
            "external_calls": 0}


def paired_results(records):
    """Only compare incidents that completed in every mode without retrieval errors."""
    by_case = {}
    for row in records:
        by_case.setdefault(row["incident_id"], []).append(row)
    complete = []
    for group in by_case.values():
        if (len(group) == len(MODES) and {r["mode"] for r in group} == set(MODES)
                and all(r["status"] == "completed" and not r.get("memory_error") for r in group)):
            complete.extend(group)
    return {"paired_cases": len(complete) // len(MODES),
            "excluded_cases": len(by_case) - len(complete) // len(MODES),
            "by_mode": summarize(complete) if complete else {},
            "quality_review": "pending"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=int, default=1)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-agent-calls", type=int, default=12)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--datapack-id")
    scope.add_argument("--configured-pack", action="store_true", help="Use the regular MEKO_DATAPACK_ID")
    operation = parser.add_mutually_exclusive_group()
    operation.add_argument("--check", action="store_true", help="Local configuration and seed check, no API calls")
    operation.add_argument("--live", action="store_true")
    args = parser.parse_args()
    if args.cases < 1 or args.max_agent_calls < args.cases * 12:
        parser.error("Budget must cover up to 12 agent invocations per case.")
    dataset = ROOT / "datasets" / "incidents.json"
    raw = dataset.read_bytes()
    rows = json.loads(raw.decode("utf-8-sig"))
    plan = build_plan(rows, args.cases, args.seed)
    print(json.dumps({"plan": plan, "maximum_agent_invocations": args.cases * 12}, indent=2))
    if not args.live and not args.check:
        print("Dry run: no API requests.")
        return
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
    if args.live and not (args.configured_pack or args.datapack_id):
        parser.error("Choose --configured-pack or --datapack-id for live execution")
    target = args.datapack_id or os.getenv("MEKO_DATAPACK_ID")
    check = preflight(target)
    print(json.dumps(check, indent=2))
    if args.check:
        return
    if check["missing_or_invalid_settings"] or check["demo_pack_conflict"]:
        parser.error("Fix the listed settings and keep the demo pack separate")
    if check["seed_checkpoint"] in {"invalid", "pending", "partial"}:
        parser.error("Reconcile the local seed checkpoint before benchmarking")
    if args.configured_pack and check["seed_checkpoint"] != "complete":
        parser.error("No full seed checkpoint. Verify the 20 seeds independently before using --datapack-id.")
    args.datapack_id = str(uuid.UUID(target))
    os.environ["MEKO_DATAPACK_ID"] = args.datapack_id
    from agents.orchestrator import process_incident
    run = ROOT / "benchmarks" / "live_results" / str(uuid.uuid4())
    run.mkdir(parents=True)
    metadata = {"dataset_sha256": hashlib.sha256(raw).hexdigest(),
                "seed": args.seed, "plan": plan, "datapack_id": args.datapack_id,
                "scope": "text-only incident analysis; no automatic repair",
                "quality_review": "manual review against dataset reference answers",
                "agent_invocation_budget": args.cases * 12}
    (run / "manifest.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    records = asyncio.run(execute(rows, plan, args.datapack_id, run / "records.jsonl", process_incident))
    summary = summarize(records)
    (run / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    paired = paired_results(records)
    (run / "paired.json").write_text(json.dumps(paired, indent=2), encoding="utf-8")
    print(json.dumps(paired, indent=2))
    print("Results:", run)
    if len(records) != len(plan) * len(MODES) or any(r["status"] != "completed" or r.get("memory_error") for r in records):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
