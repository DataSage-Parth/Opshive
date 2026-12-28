import asyncio
import time
import uuid

from agents.triage_agent import triage_incident
from agents.diagnosis_agent import diagnose_incident
from agents.resolution_agent import resolve_incident
from agents.verification_agent import verify_resolution
from agents.adaptive_router import choose_route

from services import meko_client
from services.decision_trace import explain

from services.meko_client import (
    create_conversation,
    search_memory
)

from services.memory_policy import (
    select_memories,
    build_memory_context
)

from services.memory_immune import MemoryImmuneSystem

from services.immune_integration import (
    filter_retrieved_memories,
    record_routing_outcomes
)


def local_result(text, source="local"):
    return {
        "response": text,
        "model": None,
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
        "execution_time": 0,
        "source": source,
        "llm_called": False
    }


async def run_agent(function, *args):
    result = await asyncio.to_thread(
        function,
        *args
    )

    return {
        **result,
        "llm_called": True
    }


async def process_incident(
    incident,
    mode="adaptive",
    evidence=None,
    evidence_source="unverified",
    immune_system=None
):
    if mode not in {
        "baseline",
        "memory",
        "adaptive"
    }:
        raise ValueError("Invalid execution mode")

    if not incident.strip():
        raise ValueError("Incident cannot be empty")

    run_id = str(uuid.uuid4())
    start = time.perf_counter()

    conversation_id = None
    raw_memories = []
    accepted_memories = []
    trusted = []
    quarantined = []
    immune_updates = []

    retrieval_time = 0
    immune_time = 0

    trace = []
    memory_error = None

    def record(event, detail):
        trace.append({
            "event": event,
            "detail": detail,
            "elapsed": round(
                time.perf_counter() - start, 3
            )
        })

    record("incident_received", incident)

    if mode != "baseline":

        print("\n[MEMORY] Searching Meko...")

        memory_start = time.perf_counter()

        try:
            conversation_id = await create_conversation(
                "opshive_router",
                "Adaptive incident investigation"
            )

            response = await search_memory(
                query=incident,
                conversation_id=conversation_id,
                agent_id="opshive_router",
                limit=5
            )

            raw_memories = response.get(
                "results", []
            ) or []

            record(
                "memory_retrieved",
                f"{len(raw_memories)} memories returned"
            )

        except Exception as error:
            memory_error = type(error).__name__
            raw_memories = []

            record(
                "memory_unavailable",
                memory_error
            )

        retrieval_time = round(
            time.perf_counter() - memory_start, 3
        )

        immune_start = time.perf_counter()

        try:
            immune_system = (
                immune_system
                or MemoryImmuneSystem(
                    meko_client.DATAPACK_ID
                )
            )

            filtered = filter_retrieved_memories(
                raw_memories,
                immune_system
            )

            accepted_memories = filtered["accepted"]
            quarantined = filtered["rejected"]

            trusted = select_memories(
                accepted_memories
            )

            print(
                f"[IMMUNE] Accepted: "
                f"{len(accepted_memories)}"
            )

            print(
                f"[IMMUNE] Excluded: "
                f"{len(quarantined)}"
            )

            record(
                "immune_filter_completed",
                {
                    "accepted": len(accepted_memories),
                    "excluded": len(quarantined)
                }
            )

        except Exception as error:
            accepted_memories = []
            trusted = []

            memory_error = (
                f"ImmuneSystem:{type(error).__name__}"
            )

            record(
                "immune_filter_failed",
                memory_error
            )

            print(
                "[IMMUNE] Memory safety checks "
                "unavailable. Using full investigation."
            )

        immune_time = round(
            time.perf_counter() - immune_start, 3
        )

    if mode == "adaptive":
        decision = choose_route(
            accepted_memories,
            evidence=evidence,
            evidence_source=evidence_source
        )

    else:
        decision = {
            "route": "INVESTIGATE",
            "reason": f"Controlled {mode} execution",
            "planned_llm_calls": 4,
            "planned_agents": [
                "triage",
                "diagnosis",
                "resolution",
                "verification"
            ],
            "potential_calls_saved": 0,
            "memory_id": None,
            "incident_reference": None,
            "similarity_score": None,
            "runbook": None,
            "memory_evaluations": []
        }

    route = decision["route"]

    print(f"\n[ROUTER] Selected route: {route}")
    print(f"[ROUTER] {decision['reason']}")

    record(
        "route_selected",
        decision["reason"]
    )

    rejected_ids = {
        evaluation["memory_id"]
        for evaluation in decision.get(
            "memory_evaluations", []
        )
        if evaluation.get("status") == "rejected"
        and evaluation.get("memory_id")
    }

    usable_memories = [
        memory
        for memory in accepted_memories
        if memory.get("id") not in rejected_ids
    ]

    trusted = select_memories(usable_memories)

    context_ids = []
    context = build_memory_context(trusted, included_ids=context_ids)
    decision_trace = explain(raw_memories, {"accepted": accepted_memories, "rejected": quarantined},
                             decision, context_ids=context_ids if route != "RECALL" else ())

    if (
        mode == "adaptive"
        and immune_system is not None
        and evidence_source == "sandbox"
    ):
        try:
            immune_updates = record_routing_outcomes(
                immune_system,
                decision,
                run_id
            )

        except Exception as error:
            record(
                "immune_history_error",
                type(error).__name__
            )

    if route == "RECALL":

        runbook = decision["runbook"]

        triage = local_result(
            "Triage bypassed using applicable sandbox evidence."
        )

        diagnosis = {
            "diagnosis": local_result(
                runbook["root_cause"],
                source="approved_runbook"
            ),
            "conversation_id": conversation_id,
            "memories": trusted
        }

        resolution = local_result(
            f"{runbook['resolution']}\n\n"
            f"Verification: {runbook['verification']}\n"
            f"Expected result: {runbook['expected_result']}",
            source="approved_runbook"
        )

        verification = local_result(
            "Runbook applicability checks passed. "
            "Actual repair and post-fix verification "
            "are still required."
        )

        record(
            "runbook_recalled",
            decision["incident_reference"]
        )

    elif route == "ADAPT":

        triage = local_result(
            "Triage bypassed by adaptive routing."
        )

        historical_context = (
            context
            or "Historical context unavailable."
        )

        diagnosis = {
            "diagnosis": local_result(
                historical_context,
                source="meko_memory"
            ),
            "conversation_id": conversation_id,
            "memories": trusted
        }

        print("\n[1/2] Resolution agent working...")

        resolution = await run_agent(
            resolve_incident,
            incident,
            historical_context
        )

        record(
            "agent_completed",
            "resolution"
        )

        print("\n[2/2] Verification agent working...")

        verification = await run_agent(
            verify_resolution,
            incident,
            historical_context,
            resolution["response"]
        )

        record(
            "agent_completed",
            "verification"
        )

    else:

        print("\n[1/4] Triage agent working...")

        triage = await run_agent(
            triage_incident,
            incident
        )

        record(
            "agent_completed",
            "triage"
        )

        print("\n[2/4] Diagnosis agent working...")

        diagnosis = await diagnose_incident(
            incident,
            triage["response"],
            preloaded_memories=usable_memories,
            conversation_id=conversation_id,
            use_memory=mode != "baseline"
        )

        diagnosis["diagnosis"]["llm_called"] = True

        record(
            "agent_completed",
            "diagnosis"
        )

        print("\n[3/4] Resolution agent working...")

        resolution = await run_agent(
            resolve_incident,
            incident,
            diagnosis["diagnosis"]["response"]
        )

        record(
            "agent_completed",
            "resolution"
        )

        print("\n[4/4] Verification agent working...")

        verification = await run_agent(
            verify_resolution,
            incident,
            diagnosis["diagnosis"]["response"],
            resolution["response"]
        )

        record(
            "agent_completed",
            "verification"
        )

    runs = [
        triage,
        diagnosis["diagnosis"],
        resolution,
        verification
    ]

    actual_calls = sum(
        bool(run.get("llm_called"))
        for run in runs
    )

    reported = [run.get("total_tokens") for run in runs if run.get("llm_called")]
    total_tokens = sum(reported) if all(type(n) is int and n >= 0 for n in reported) else None

    record(
        "execution_completed",
        f"{actual_calls} Gemini agent calls"
    )

    return {
        "run_id": run_id,
        "incident": incident,
        "mode": mode,
        "route": route,
        "decision": decision,
        "decision_trace": decision_trace,
        "triage": triage,
        "diagnosis": diagnosis,
        "resolution": resolution,
        "verification": verification,
        "execution_trace": trace,
        "memory_error": memory_error,
        "immune_system": {
            "excluded_memories": quarantined,
            "incompatible_memories": list(
                sorted(rejected_ids)
            ),
            "health_updates": immune_updates
        },
        "metrics": {
            "agents_executed": actual_calls,
            "llm_calls": actual_calls,
            "llm_calls_saved": 4 - actual_calls,
            "total_tokens": total_tokens,
            "retrieval_time": retrieval_time,
            "immune_processing_time": immune_time,
            "retrieved_memories": len(raw_memories),
            "trusted_memories": len(trusted),
            "immune_excluded_memories": len(
                quarantined
            ),
            "incompatible_memories": len(
                rejected_ids
            ),
            "context_characters": len(context),
            "execution_time": round(
                time.perf_counter() - start, 3
            )
        }
    }