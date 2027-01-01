"""Explicit, synthetic-only Meko native context experiment."""
import argparse
import asyncio
import json
import time

TOOLS = ("conversation_create", "memory_add", "memory_search",
         "context_search", "conversation_add_message", "track_token_usage",
         "artifact_put", "knowledgebase_search", "selflearning_status",
         "selflearning_verify", "conversation_get")


async def discover(session):
    from mcp import types
    schemas = {}
    seen = set()
    cursor = None
    for _ in range(20):
        params = types.PaginatedRequestParams(cursor=cursor) if cursor else None
        page = await session.list_tools(params=params)
        for tool in page.tools:
            if tool.name in TOOLS:
                schemas[tool.name] = tool.input_schema
        cursor = getattr(page, "next_cursor", None)
        if not cursor:
            return schemas
        if cursor in seen:
            break
        seen.add(cursor)
    raise RuntimeError("Meko discovery pagination did not terminate")


def scoped_arguments(schema, values):
    properties = schema.get("properties", {})
    if "datapack_id" not in properties or not values.get("datapack_id"):
        raise ValueError("Explicit datapack scope required")
    args = {key: value for key, value in values.items() if key in properties}
    missing = set(schema.get("required", [])) - args.keys()
    if missing:
        raise ValueError("Unsupported required fields: " + ", ".join(sorted(missing)))
    from jsonschema import validate
    validate(instance=args, schema=schema)
    return args


def _source_summary(bucket):
    # Conversation threads supply context around hits, not additional matches.
    status = None
    hits = bucket
    if isinstance(bucket, dict):
        status = bucket.get("status")
        hits = next((bucket[key] for key in ("hits", "results", "memories", "chunks", "documents", "items")
                     if isinstance(bucket.get(key), list)), None)
    count = len(hits) if isinstance(hits, list) else None
    if not isinstance(status, str) or not status:
        status = "returned" if count is not None else "unrecognized"
    return {"count": count, "status": status}


def context_summary(result):
    if not isinstance(result, dict):
        raise ValueError("Unexpected context response")
    # Meko wraps the source buckets in results. Also accept older flat replies.
    buckets = result.get("results", result)
    if not isinstance(buckets, dict):
        buckets = {}
    summary = {name: _source_summary(buckets.get(name))
               for name in ("memory", "knowledge_base", "conversation")}
    return {"sources": summary, "match_quality": result.get("match_quality")}


async def probe():
    from services import meko_client as client
    async with client.meko_session() as session:
        schemas = await discover(session)
    return schemas


async def experiment(query):
    from services import meko_client as client
    if not client.DATAPACK_ID:
        raise RuntimeError("Configure MEKO_DATAPACK_ID for the live probe")
    schemas = await probe()
    schema = schemas.get("context_search")
    if not schema:
        raise RuntimeError("context_search unavailable")
    required = {"query", "datapack_id", "conversation_id"}
    if not required.issubset(schema.get("properties", {})):
        raise RuntimeError("Incompatible context_search schema")
    conversation = await client.create_conversation("opshive_context_reviewer", "Synthetic context evaluation")
    args = scoped_arguments(schema, {
        "query": query, "conversation_id": conversation,
        "agent_id": "opshive_context_reviewer", "datapack_id": client.DATAPACK_ID,
        "limit": 5
    })
    start = time.perf_counter()
    result = await client.call_tool("context_search", args)
    return {"tool": "context_search", "elapsed_seconds": round(time.perf_counter()-start, 3),
            "summary": context_summary(result),
            "response_fields": sorted(result), "repair_authorized": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--discover", action="store_true")
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    if args.discover and args.live:
        parser.error("Choose one operation")
    if args.discover:
        result = asyncio.run(probe())
    elif args.live:
        result = asyncio.run(experiment("Synthetic local Redis connection refused on an incorrect application port"))
    else:
        result = {"mode": "dry_run", "tools_to_discover": TOOLS, "external_calls": 0}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        raise SystemExit(f"{type(error).__name__}: check Meko configuration, tool availability and quota.") from None
