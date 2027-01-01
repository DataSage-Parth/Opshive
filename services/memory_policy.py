import hashlib
import re
import math



MIN_SIMILARITY = 0.45
MAX_MEMORIES = 3
MAX_CONTEXT_CHARS = 3000

TRUSTED_STATUSES = {
    "verified",
    "known_solution"
}

INACTIVE_STATES = {
    "outdated",
    "superseded",
    "revoked",
    "failed",
    "invalidated"
}


def normalize_text(text):
    return re.sub(
        r"\s+", " ", text.strip().lower()
    )


def memory_fingerprint(text):
    return hashlib.sha256(
        normalize_text(text).encode("utf-8")
    ).hexdigest()


def get_similarity(item):
    try:
        score = float(
            item.get(
                "raw_similarity_score",
                item.get("score", 0)
            )
        )

        return score if math.isfinite(score) else 0.0

    except (ValueError, TypeError):
        return 0.0


def select_memories(
    memories,
    min_similarity=MIN_SIMILARITY,
    max_memories=MAX_MEMORIES
):
    selected = []
    fingerprints = set()

    ranked = sorted(
        memories,
        key=get_similarity,
        reverse=True
    )

    for item in ranked:
        metadata = item.get("metadata") or {}

        status = metadata.get("status")
        lifecycle = metadata.get(
            "lifecycle", "active"
        )

        if status not in TRUSTED_STATUSES:
            continue

        if lifecycle in INACTIVE_STATES:
            continue

        score = get_similarity(item)

        if score < min_similarity:
            continue

        text = item.get("memory")

        if not isinstance(text, str):
            continue

        if not text.strip():
            continue

        fingerprint = memory_fingerprint(text)

        if fingerprint in fingerprints:
            continue

        fingerprints.add(fingerprint)

        selected.append({
            "id": item.get("id"),
            "incident_id": metadata.get("incident_id"),
            "memory": text.strip(),
            "score": score,
            "agent_id": item.get("agent_id"),
            "version": metadata.get("version", 1),
            "lifecycle": lifecycle,
            "fingerprint": fingerprint
        })

        if len(selected) >= max_memories:
            break

    return selected


def build_memory_context(
    memories,
    max_chars=MAX_CONTEXT_CHARS,
    included_ids=None
):
    blocks = []
    used_chars = 0

    for item in memories:
        reference = (
            item.get("incident_id")
            or item.get("id")
            or "Unknown"
        )

        block = (
            f"Historical incident: {reference}\n"
            f"{item['memory']}"
        )

        separator = "\n\n" if blocks else ""

        if used_chars + len(separator) + len(block) > max_chars:
            continue

        if included_ids is not None:
            included_ids.append(item.get('id'))
        blocks.append(block)
        used_chars += len(separator) + len(block)

    return "\n\n".join(blocks)