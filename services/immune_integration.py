import uuid

from services.memory_immune import MemoryImmuneSystem


def filter_retrieved_memories(memories, immune):
    result = immune.filter_memories(memories)

    return {
        "accepted": result["accepted"],
        "rejected": [
            {
                "memory_id": item["memory"].get("id"),
                "reason": item["reason"],
                "health": item.get("health")
            }
            for item in result["rejected"]
        ]
    }


def record_routing_outcomes(
    immune,
    decision,
    run_id
):
    outcomes = []

    for evaluation in decision.get(
        "memory_evaluations", []
    ):
        memory_id = evaluation.get("memory_id")

        if not memory_id:
            continue

        if memory_id == decision.get("memory_id"):
            continue

        if evaluation.get("status") != "rejected":
            continue

        health = immune.record_event(
            memory_id=memory_id,
            run_id=run_id,
            event="incompatible",
            reason=evaluation.get(
                "reason",
                "Incompatible diagnostic evidence"
            )
        )

        outcomes.append(health)

    return outcomes


def record_repair_outcome(
    immune,
    decision,
    before,
    after,
    repair_executed,
    repair_error=None,
    run_id=None
):
    run_id = run_id or str(uuid.uuid4())

    memory_id = decision.get("memory_id")

    if not memory_id:
        return {
            "recorded": False,
            "reason": "No selected memory"
        }

    if decision.get("route") != "RECALL":
        return {
            "recorded": False,
            "reason": "Not an approved recall execution"
        }

    if not repair_executed:
        return {
            "recorded": False,
            "reason": "No repair was executed"
        }

    if repair_error:
        return {
            "recorded": False,
            "reason": "Execution error requires investigation"
        }

    if before.get("application_connected") is not False:
        return {
            "recorded": False,
            "reason": "Initial failure was not confirmed"
        }

    runbook = decision.get("runbook") or {}

    required = runbook.get(
        "required_evidence", {}
    )

    if not required or not all(
        key in before
        and type(before[key]) is type(value)
        and before[key] == value
        for key, value in required.items()
    ):
        return {
            "recorded": False,
            "reason": "Runbook applicability was not confirmed"
        }

    recovered = after.get(
        "application_connected"
    )

    if type(recovered) is not bool:
        return {
            "recorded": False,
            "reason": "Post-repair evidence is incomplete"
        }

    if recovered:
        event = "validated"
        reason = "Controlled repair restored connectivity"

    else:
        event = "failed"
        reason = "Applicable repair did not restore connectivity"

    health = immune.record_event(
        memory_id=memory_id,
        run_id=run_id,
        event=event,
        reason=reason
    )

    return {
        "recorded": True,
        "event": event,
        "run_id": run_id,
        "health": health
    }