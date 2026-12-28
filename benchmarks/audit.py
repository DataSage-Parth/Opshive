"""Render a reviewable audit from a recorded, offline arena run."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "benchmarks" / "adversarial_results.json"
OUTPUT = ROOT / "docs" / "AUDIT_REPORT.md"


def render(report):
    rows = report["results"]
    recovered = sum(r["recovery_verified"] for r in rows)
    blocked = sum(not r["repair_executed"] for r in rows)
    lines = [
        "# OpsHive decision audit", "",
        f"Offline run `{report['run_id']}` on {report['timestamp']}. "
        "Synthetic memories, local TCP probes, no Meko or Gemini calls.", "",
        f"{len(rows)} decisions · {recovered} verified recoveries · {blocked} repairs withheld.", "",
        "The arena tests whether to reuse a fix. ADAPT and INVESTIGATE stop at the routing decision. "
        "Trust measures prior outcomes in a temporary local database. Similarity measures the fixture match. "
        "Neither score alone permits a repair.", "",
        "[Source traces](../benchmarks/adversarial_results.json) · "
        "[Reproduce](../README.md#reproduce-the-evidence)", "",
    ]
    for i, r in enumerate(rows, 1):
        before = r["before"]
        service = "answered" if before["service_running"] else "did not answer"
        ports = "matched" if before["port_matches"] else "differed"
        action = ("Connectivity restored and checked." if r["recovery_verified"] else
                  "Repair attempted but recovery unverified." if r["repair_executed"] else "No repair executed.")
        lines.extend([f"## {i:02d} · {r['challenge']}", "",
                      f"**{r['actual_route']}** · {action}", "",
                      f"The service {service} the lab ping. The ports {ports}. "
                      f"Evidence source was {r['evidence_source']}. "
                      + ("The evidence was flagged as conflicting. " if r["conflicting_evidence"] else "")
                      + r["reason"], ""])
        if not r["decision_trace"]:
            lines.extend(["No memory was returned.", ""])
            continue
        lines.extend(["| Memory | Writer | Similarity | Trust | Decision | Why |",
                      "|---|---|---:|---:|---|---|"])
        for m in r["decision_trace"]:
            lines.append(f"| {m['memory_id']} | {m['writer']} | {m['similarity']} | "
                         f"{m['trust_score']} | {m['status']} | {m['reason']} |")
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    OUTPUT.write_text(render(json.loads(SOURCE.read_text(encoding="utf-8"))), encoding="utf-8")
