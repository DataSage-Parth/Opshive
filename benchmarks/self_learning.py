"""Opt-in Meko status and a single, explicitly selected synthetic replay."""
import argparse
import asyncio
import json
import os
import uuid

ACTIONS = ("add_context", "clarify_prompts", "refresh_sources", "check_source_errors")
OUTCOMES = ("improved", "no_change", "worse", "no_baseline")


def status_summary(response):
    """Keep recognized action labels and aggregate counts. Never print provider free text."""
    actions = set()
    counts = {}
    # Output allowlist only. Missing counts stay absent, never inferred from list lengths.
    groups = {"summary", "totals", "counts", "match_quality", "bands", "searches", "results"}
    measures = {"total", "high", "mid", "low", "searches", "total_searches",
                "high_count", "mid_count", "low_count"}

    def visit(value, path=()):
        if not isinstance(value, dict):
            return
        for key, item in value.items():
            if key in measures and type(item) is int and item >= 0:
                counts[".".join((*path, key))] = item
            if key in groups and len(path) < 3:
                visit(item, (*path, key))
            if key in ("todos", "to_dos", "open_todos") and isinstance(item, list):
                for entry in item:
                    labels = [entry.get(k) for k in ("todo_id", "id", "type")] if isinstance(entry, dict) else [entry]
                    actions.update(label for label in labels if label in ACTIONS)

    visit(response)
    return {"recognized_counts": counts, "recognized_actions": sorted(actions),
            "interpretation": "partial" if counts or actions else "unrecognized"}


def verify_summary(response):
    outcome = response.get("outcome")
    indexing = response.get("indexing")
    unchanged = response.get("nothing_added_since_last_run")
    return {
        "outcome": outcome if outcome in OUTCOMES else "unrecognized",
        "indexing": indexing if type(indexing) is bool else None,
        "nothing_added_since_last_run": unchanged if type(unchanged) is bool else None,
        "new_improvement_confirmed": outcome == "improved" and indexing is False and unchanged is False,
    }


async def run(*, log_id=None, test_prompt_id=None):
    from services import meko_client, native

    pack = str(uuid.UUID(meko_client.DATAPACK_ID))
    demo = os.getenv("MEKO_DEMO_DATAPACK_ID", "").strip()
    if demo and str(uuid.UUID(demo)) == pack:
        raise ValueError("Use a separate synthetic pack")
    if log_id is not None and test_prompt_id is not None:
        raise ValueError("Select only one replay target")
    options = {"datapack_id": pack}
    if log_id is None and test_prompt_id is None:
        tool = "selflearning_status"
        options["last"] = "14d"
    else:
        tool = "selflearning_verify"
        field = "log_id" if log_id is not None else "test_prompt_id"
        options[field] = str(uuid.UUID(log_id if log_id is not None else test_prompt_id))
    catalog = await native.schemas()
    response = await native.invoke(catalog, tool, **options)
    summary = status_summary(response) if tool == "selflearning_status" else verify_summary(response)
    return {"tool": tool, "repair_authorized": False, **summary}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Allow one operation on MEKO_DATAPACK_ID")
    target = parser.add_mutually_exclusive_group()
    target.add_argument("--log-id", help="Save and replay a single synthetic search log UUID")
    target.add_argument("--test-prompt-id", help="Replay an existing synthetic test prompt UUID")
    args = parser.parse_args()
    if not args.live:
        operation = "verify" if args.log_id is not None or args.test_prompt_id is not None else "status"
        print(json.dumps({"mode": "dry_run", "operation": operation, "external_calls": 0}))
        return
    try:
        result = asyncio.run(run(log_id=args.log_id, test_prompt_id=args.test_prompt_id))
    except Exception as error:
        raise SystemExit(f"{type(error).__name__}: check pack, permissions, schema and quota. "
                         "Check the portal before retrying any replay.") from None
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
