import json
import uuid

from services.meko_client import (
    create_conversation,
    save_memory
)

from services.memory_policy import (
    select_memories,
    memory_fingerprint
)


def extract_trusted_memories(memories):
    return select_memories(memories)


async def store_verified_solution(
    incident,
    confirmed_cause,
    successful_fix,
    verification_evidence
):
    incident_id = f"OPS-{uuid.uuid4().hex[:12].upper()}"
    agent_id = "opshive_feedback"

    conversation_id = await create_conversation(
        agent_id,
        f"Verified incident {incident_id}"
    )

    memory = f"""
Incident reference: {incident_id}

Reported incident:
{incident}

Human-confirmed root cause:
{confirmed_cause}

Successful resolution:
{successful_fix}

Verification evidence:
{verification_evidence}

Verification status:
Human confirmed.
"""

    result = await save_memory(
        text=memory.strip(),
        conversation_id=conversation_id,
        agent_id=agent_id,
        metadata={
            "incident_id": incident_id,
            "status": "verified",
            "source": "human_feedback",
            "version": 1,
            "lifecycle": "active",
            "fingerprint": memory_fingerprint(
                confirmed_cause + "\n" + successful_fix
            )
        }
    )

    if not isinstance(result, dict):
        raise RuntimeError(
            "Unexpected memory response"
        )

    memories = result.get("results") or []

    memory_ids = [
        item["id"]
        for item in memories
        if item.get("id")
    ]

    if not memory_ids:
        raise RuntimeError(
            "Memory storage was not confirmed"
        )

    return {
        "incident_id": incident_id,
        "memory_ids": memory_ids,
        "status": "stored",
        "meko_response": result
    }