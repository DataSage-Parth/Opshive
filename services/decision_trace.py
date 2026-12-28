"""Explain decisions after routing. No scores or permissions are changed here."""
from services.memory_policy import MIN_SIMILARITY, TRUSTED_STATUSES, INACTIVE_STATES, get_similarity


def explain(rows, filtered, decision, *, context_ids=(), withheld=False):
    records = []
    accepted = {m["id"]: m["immune_health"] for m in filtered["accepted"]}
    excluded = {m["memory_id"]: m for m in filtered["rejected"]}
    evaluated = {m["memory_id"]: m for m in decision["memory_evaluations"]}
    for row in rows:
        mid = row.get("id")
        meta = row.get("metadata") or {}
        gate = evaluated.get(mid, {})
        score = get_similarity(row)
        health = accepted.get(mid) or excluded.get(mid, {}).get("health") or {}
        status = "rejected"
        if mid in excluded:
            reason = excluded[mid]["reason"]
        elif mid not in accepted:
            reason = "Safety checks unavailable"
        elif meta.get("status") not in TRUSTED_STATUSES:
            reason = "Missing or untrusted verification status"
        elif meta.get("lifecycle") in INACTIVE_STATES:
            reason = "Inactive memory: " + meta["lifecycle"]
        elif score < MIN_SIMILARITY:
            reason = "Below the similarity threshold"
        elif gate.get("status") == "rejected":
            reason = gate["reason"]
        elif mid == decision["memory_id"] and decision["route"] == "RECALL":
            status = "withheld" if withheld else "used"
            reason = "Handoff checks failed" if withheld else gate["reason"]
        elif mid in context_ids:
            status = "context only"
            reason = gate.get("reason", decision["reason"])
        else:
            status = "not used"
            reason = ("Another eligible memory was selected" if gate and decision["route"] == "RECALL"
                      else decision["reason"] if not evaluated else "Outside the selected context")
        records.append({"memory_id": mid, "reference": meta.get("incident_id"),
                        "writer": row.get("agent_id"), "trust_score": health.get("trust_score"),
                        "similarity": score, "status": status, "reason": reason})
    return records
