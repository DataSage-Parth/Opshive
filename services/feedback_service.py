import json
from pathlib import Path
from datetime import datetime, timezone

from services.memory_service import store_verified_solution


BASE_DIR = Path(__file__).resolve().parent.parent
FEEDBACK_FILE = BASE_DIR / "datasets" / "feedback.jsonl"


def log_feedback(record):
    FEEDBACK_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with FEEDBACK_FILE.open(
        "a", encoding="utf-8"
    ) as file:
        file.write(
            json.dumps(record, default=str) + "\n"
        )


async def submit_feedback(
    incident,
    worked,
    confirmed_cause="",
    successful_fix="",
    evidence="",
    notes=""
):
    record = {
        "incident": incident,
        "worked": worked,
        "confirmed_cause": confirmed_cause,
        "successful_fix": successful_fix,
        "evidence": evidence,
        "notes": notes,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "memory_status": "not_stored"
    }

    if not worked:
        log_feedback(record)
        return record

    if not all([
        confirmed_cause.strip(),
        successful_fix.strip(),
        evidence.strip()
    ]):
        raise ValueError(
            "Confirmed cause, successful fix and "
            "verification evidence are required."
        )

    try:
        memory = await store_verified_solution(
            incident,
            confirmed_cause,
            successful_fix,
            evidence
        )

        record["memory_status"] = "stored"
        record["memory"] = memory

    except Exception as error:
        record["memory_status"] = "unconfirmed"
        record["error_type"] = type(error).__name__

    log_feedback(record)

    return record