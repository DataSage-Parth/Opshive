"""Optional post-decision writes. Never authorize a repair from a trace."""
import base64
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


async def capture(report, conversation_id, *, agent="opshive_router", pack=None, catalog=None, analysis=None):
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
    if status["conversation"].startswith("saved"):
        status["usage"] = await track_usage(analysis or report, catalog, scope, data["message_id"])
    evidence = recovery_evidence(report)
    if evidence:
        try:
            raw = json.dumps(evidence, sort_keys=True).encode("utf-8")
            saved = await native.invoke(catalog, "artifact_put", agent_id=agent, **scope,
                                        content_type="application/json",
                                        filename="opshive-" + evidence["run_id"] + ".json",
                                        content_base64=base64.b64encode(raw).decode("ascii"))
            status["artifact"] = "saved" if saved.get("content_hash") else "unconfirmed"
        except Exception:
            status["artifact"] = "failed or unsupported"
    return status


def recovery_evidence(report):
    from agents.adaptive_router import RUNBOOKS, matches_evidence
    scenario = report.get("scenario")
    family = {"wrong_port": "REDIS-PORT", "service_stopped": "REDIS-STOPPED"}.get(scenario)
    before, after = report.get("before", {}), report.get("after", {})
    if not (family and report["route"] in ("VERIFY", "RECALL")
            and report.get("repair_executed") is True and report.get("recovery_verified") is True
            and not report.get("repair_error") and before.get("application_connected") is False
            and matches_evidence(RUNBOOKS[family]["required_evidence"], before)
            and matches_evidence({"application_connected": True, "service_running": True,
                                  "port_matches": True, "service": "redis"}, after)
            and re.fullmatch(r"[a-f0-9-]{32,36}", report["run_id"])):
        return None
    fields = ("service_running", "port_matches", "application_connected")
    return {"run_id": report["run_id"], "scenario": scenario, "route": report["route"],
            "runbook": family + "-01", "lab": "local TCP simulator",
            "before": {key: before[key] for key in fields},
            "after": {key: after[key] for key in fields}}


async def capture_analysis(result):
    return await capture(result, result["diagnosis"].get("conversation_id"))


async def track_usage(result, catalog, scope, message_id):
    fields = ("input_tokens", "output_tokens", "total_tokens")
    sent = missing = 0
    for name in ("triage", "diagnosis", "resolution", "verification"):
        run = result.get(name, {})
        if name == "diagnosis":
            run = run.get("diagnosis", {})
        if run.get("llm_called") is not True:
            continue
        counts = {k: run.get(k) for k in fields}
        if not run.get("reported_model") or any(type(v) is not int or v < 0 for v in counts.values()):
            missing += 1
            continue
        try:
            response = await native.invoke(catalog, "track_token_usage", **scope, message_id=message_id,
                                           name=name, model=run["reported_model"], **counts)
            if not response or response.get("success") is False:
                return f"{sent} sent, next unconfirmed"
            sent += 1
        except Exception:
            return f"{sent} sent, failed or unsupported"
    return f"{sent} sent, {missing} incomplete"
