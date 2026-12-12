from services.memory_policy import select_memories


RECALL_THRESHOLD = 0.80
ADAPT_THRESHOLD = 0.60
EVIDENCE_RECALL_THRESHOLD = 0.45

RUNBOOKS = {
    "REDIS-STOPPED": {
        "required_evidence": {
            "service": "redis",
            "service_running": False,
            "port_matches": True
        },
        "root_cause": "The intended Redis service is stopped.",
        "resolution": "Start the intended Redis service.",
        "verification": "Run redis-cli ping against the intended endpoint.",
        "expected_result": "PONG"
    },
    "REDIS-PORT": {
        "required_evidence": {
            "service": "redis",
            "service_running": True,
            "port_matches": False
        },
        "root_cause": "The application uses an incorrect Redis port.",
        "resolution": "Correct the application's Redis port configuration.",
        "verification": "Test connectivity to the configured Redis endpoint.",
        "expected_result": "Successful connection"
    }
}


def get_family(memory):
    incident_id = memory.get("incident_id") or ""

    if incident_id.endswith("-01"):
        return incident_id[:-3]

    return incident_id


def matches_evidence(required, observed):
    return all(
        key in observed
        and type(observed[key]) is type(value)
        and observed[key] == value
        for key, value in required.items()
    )


def contradicts_evidence(required, observed):
    return any(
        key in observed
        and (
            type(observed[key]) is not type(value)
            or observed[key] != value
        )
        for key, value in required.items()
    )


def build_decision(
    route,
    reason,
    memory=None,
    runbook=None,
    evaluations=None
):
    plans = {
        "RECALL": [],
        "ADAPT": [
            "resolution",
            "verification"
        ],
        "INVESTIGATE": [
            "triage",
            "diagnosis",
            "resolution",
            "verification"
        ]
    }

    agents = plans[route]

    return {
        "route": route,
        "reason": reason,
        "planned_agents": agents,
        "planned_llm_calls": len(agents),
        "potential_calls_saved": 4 - len(agents),
        "memory_id": (
            memory.get("id") if memory else None
        ),
        "incident_reference": (
            memory.get("incident_id")
            if memory else None
        ),
        "similarity_score": (
            memory.get("score")
            if memory else None
        ),
        "runbook": runbook,
        "memory_evaluations": evaluations or []
    }


def choose_route(
    memories,
    evidence=None,
    evidence_source="unverified"
):
    evidence = evidence or {}

    trusted = select_memories(
        memories,
        max_memories=5
    )

    evaluations = []

    if not trusted:
        return build_decision(
            "INVESTIGATE",
            "No relevant trusted memory found."
        )

    if evidence.get("conflicting_evidence"):
        return build_decision(
            "INVESTIGATE",
            "Conflicting diagnostic evidence detected."
        )

    if evidence.get("application_connected") is True:
        return build_decision(
            "INVESTIGATE",
            "Application is already connected. "
            "Automatic remediation is unnecessary."
        )

    best = trusted[0]

    exact_matches = []
    compatible = []
    contradictions = []

    for memory in trusted:
        family = get_family(memory)
        score = memory["score"]
        runbook = RUNBOOKS.get(family)

        evaluation = {
            "memory_id": memory.get("id"),
            "incident_reference": memory.get(
                "incident_id"
            ),
            "similarity_score": score,
            "status": "partial",
            "reason": "No complete evidence match"
        }

        if runbook is None:
            evaluation["reason"] = (
                "No approved local runbook"
            )

            compatible.append(memory)

        else:
            required = runbook["required_evidence"]

            if contradicts_evidence(
                required,
                evidence
            ):
                evaluation["status"] = "rejected"

                evaluation["reason"] = (
                    "Contradicts current diagnostic evidence"
                )

                contradictions.append(memory)

            elif matches_evidence(
                required,
                evidence
            ):
                compatible.append(memory)

                evaluation["status"] = "matched"

                evaluation["reason"] = (
                    "All required diagnostic conditions match"
                )

                if (
                    evidence_source == "sandbox"
                    and score >= EVIDENCE_RECALL_THRESHOLD
                    and memory.get("incident_id")
                    == f"{family}-01"
                ):
                    exact_matches.append(
                        (memory, runbook)
                    )

            else:
                compatible.append(memory)

        evaluations.append(evaluation)

    if exact_matches:
        families = {
            get_family(memory)
            for memory, _ in exact_matches
        }

        if len(families) > 1:
            return build_decision(
                "INVESTIGATE",
                "Multiple applicable runbooks conflict.",
                best,
                evaluations=evaluations
            )

        selected_memory, selected_runbook = max(
            exact_matches,
            key=lambda item: item[0]["score"]
        )

        return build_decision(
            "RECALL",
            "Trusted memory and complete sandbox "
            "evidence match an approved runbook.",
            selected_memory,
            selected_runbook,
            evaluations
        )

    if contradictions:
        return build_decision(
            "INVESTIGATE",
            "Historical solution contradicts "
            "current diagnostic evidence.",
            best,
            evaluations=evaluations
        )

    if not compatible:
        return build_decision(
            "INVESTIGATE",
            "No compatible historical solution.",
            best,
            evaluations=evaluations
        )

    best = compatible[0]
    score = best["score"]

    if len(compatible) > 1:
        second = compatible[1]

        different_family = (
            get_family(best) != get_family(second)
        )

        close_scores = (
            abs(score - second["score"]) < 0.05
        )

        if different_family and close_scores:
            return build_decision(
                "INVESTIGATE",
                "Multiple competing historical "
                "solutions found.",
                best,
                evaluations=evaluations
            )

    if score >= ADAPT_THRESHOLD:
        return build_decision(
            "ADAPT",
            "Relevant historical memory requires "
            "adaptation and review.",
            best,
            evaluations=evaluations
        )

    return build_decision(
        "INVESTIGATE",
        "Historical memory is insufficient "
        "for reduced reasoning.",
        best,
        evaluations=evaluations
    )