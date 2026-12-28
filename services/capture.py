"""Optional post-decision writes. Never authorize a repair from a trace."""
import json
import os
import re

from services import native, meko_client


def summary(report):
    scenario = report.get("scenario")
    incident = scenario if scenario in {"wrong_port", "service_stopped"} else "incident desk"
    outcome = ("recovery verified" if report.get("recovery_verified")
               else "recovery not verified" if report.get("repair_executed")
               else "no repair executed")
    # Do not send the incident text, model output, memory contents or connection details.
    return {
        "run_id": report["run_id"], "incident": incident, "route": report["route"],
        "reason": report.get("routing_reason") or report.get("reason") or report.get("decision", {}).get("reason"),
        "outcome": outcome, "handoff_checks": report.get("checks"),
        "memories": [{"id": m["memory_id"], "action": m["status"], "reason": m["reason"]}
                     for m in report.get("decision_trace", [])
                     if isinstance(m["memory_id"], str) and re.fullmatch(r"[\w.:-]{1,128}", m["memory_id"])],
    }


async def capture(report, conversation_id, *, agent="opshive_router", pack=None, catalog=None):
    if os.getenv("OPSHIVE_CAPTURE") != "1":
        return {"conversation": "disabled"}
    if not conversation_id:
        return {"conversation": "no conversation"}
    scope = dict(conversation_id=conversation_id, datapack_id=pack or meko_client.DATAPACK_ID)
    try:
        if catalog is None:
            catalog = await native.schemas()
    except Exception:
        return {"conversation": "discovery failed"}
    status = {}
    try:
        payload = summary(report)
        data = await native.invoke(catalog, "conversation_add_message", agent_id=agent, **scope,
                                   input=f"OpsHive {payload['incident']} / {payload['run_id']}",
                                   output=json.dumps(payload), seed=payload["run_id"])
        confirmed = data.get("message_id") and data.get("conversation_id", conversation_id) == conversation_id
        status["conversation"] = "saved" if confirmed else "unconfirmed"
        if confirmed and data.get("conversation_search_skipped"):
            status["conversation"] = "saved, search skipped"
    except Exception:
        status["conversation"] = "failed or unsupported"
    return status


async def capture_analysis(result):
    return await capture(result, result["diagnosis"].get("conversation_id"))
