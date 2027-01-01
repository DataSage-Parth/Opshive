"""Independent review of two recorded decisions. No repairs or provider calls by default."""
import argparse
import asyncio
import json
import os
import uuid
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
ARTICLE = ROOT / "knowledge" / "redis-lab.txt"
REFERENCES = ("REDIS-PORT-01", "REDIS-STOPPED-01")
QUESTION = "Redis connection refused in the TCP lab. How do the ping and port checks distinguish the two faults?"
REVIEWER = "opshive_context_reviewer"


def clauses():
    lines = ARTICLE.read_text(encoding="utf-8").splitlines()
    return {ref: next(line for line in lines if line.startswith(ref + " requires ")) for ref in REFERENCES}


def match_clauses(response):
    """Count only matching text from identified chunks. Never echo a document or ID."""
    hits = response.get("results")
    if (response.get("detail") or not isinstance(hits, list)
            or any(not isinstance(hit, dict) or not isinstance(hit.get("chunk_text"), str)
                   or not isinstance(hit.get("document_id"), str) or not hit["document_id"].strip()
                   for hit in hits)):
        raise ValueError("Unrecognized knowledge result")
    chunks = [" ".join(hit["chunk_text"].split()) for hit in hits]
    return {ref: any(line in text for text in chunks) for ref, line in clauses().items()}


async def search():
    from services import native, meko_client
    pack = str(uuid.UUID(meko_client.DATAPACK_ID))
    demo = os.getenv("MEKO_DEMO_DATAPACK_ID", "").strip()
    if demo and str(uuid.UUID(demo)) == pack:
        raise ValueError("Use a separate pack")
    catalog = await native.schemas()
    scope = dict(datapack_id=pack, agent_id=REVIEWER)
    args = dict(**scope, query=QUESTION, limit=3)
    # Reject incompatible schemas before spending a conversation.
    native.arguments(catalog, "knowledgebase_search", **args, conversation_id=str(uuid.uuid4()))
    created = await native.invoke(catalog, "conversation_create", **scope, title="Synthetic policy review")
    cid = created.get("id") or created.get("conversation_id")
    if not isinstance(cid, str) or not cid.strip():
        raise ValueError("No confirmed conversation")
    result = await native.invoke(catalog, "knowledgebase_search", **args, conversation_id=cid)
    return match_clauses(result)


def observations():
    data = json.loads((ROOT / "benchmarks/recorded_handoffs.json").read_text(encoding="utf-8"))
    return [{"incident": index, "ref": c["reference"], "similarity": c["similarity"],
             "trust": c["trust"], "used": c["decision"] == "used",
             "running": row["before"]["service_running"], "aligned": row["before"]["port_matches"]}
            for index, row in enumerate(data["runs"], 1) for c in row["candidates"]]


def postgres_review(dsn, rows, matches):
    """Join observations to reviewed predicates, ranking independently of the saved verdict."""
    import psycopg
    from psycopg.conninfo import conninfo_to_dict
    from psycopg.rows import dict_row
    from psycopg.types.json import Jsonb

    options = conninfo_to_dict(dsn)
    if not options.get("host") or options.get("service") or options.get("hostaddr"):
        raise ValueError("Specify an explicit host")
    if options["host"] not in {"localhost", "127.0.0.1", "::1"}:
        if options.get("sslmode") != "verify-full":
            raise ValueError("Remote reviews require verified TLS")
    sql = (ROOT / "benchmarks/context_review.sql").read_text(encoding="utf-8")
    with psycopg.connect(dsn, connect_timeout=6, row_factory=dict_row) as db:
        db.read_only = True
        db.execute("SET LOCAL statement_timeout = '5s'")
        db.execute("SET LOCAL search_path = pg_catalog")
        return db.execute(sql, (Jsonb(rows), Jsonb(matches))).fetchall()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--knowledge", action="store_true", help="Create one Meko conversation and search once")
    parser.add_argument("--postgres", action="store_true", help="Read-only SQL via OPSHIVE_AUDIT_DSN")
    args = parser.parse_args()
    load_dotenv(ROOT / ".env")
    rows = observations()
    result = {"source": "recorded handoffs", "repair_authorized": False,
              "knowledge": "not requested", "postgres": "not requested"}
    try:
        dsn = os.getenv("OPSHIVE_AUDIT_DSN", "").strip()
        if args.postgres and not dsn:
            raise ValueError("Missing audit DSN")
        matches = {}
        if args.knowledge:
            matches = asyncio.run(search())
            result["knowledge"] = matches
        if args.postgres:
            result["postgres"] = postgres_review(dsn, rows, matches)
        if not (args.knowledge or args.postgres):
            result.update(external_calls=0, candidates=rows)
    except Exception as error:
        print(json.dumps(result, indent=2))
        raise SystemExit(f"{type(error).__name__}: review incomplete. Check local settings and permissions. "
                         "Inspect Meko before retrying.") from None
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
