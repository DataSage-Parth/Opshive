import json
import uuid

from pathlib import Path
from datetime import datetime, timezone


BASE_DIR = Path(__file__).resolve().parent.parent

METRICS_FILE = (
    BASE_DIR
    / "benchmarks"
    / "execution_metrics.jsonl"
)


def save_metrics(result):
    METRICS_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    runs = {
        "triage": result["triage"],
        "diagnosis": result["diagnosis"]["diagnosis"],
        "resolution": result["resolution"],
        "verification": result["verification"]
    }

    record = {
        "run_id": result.get("run_id") or str(uuid.uuid4()),
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "incident": result["incident"],
        "mode": result.get("mode", "memory"),
        "route": result.get(
            "route", "INVESTIGATE"
        ),
        "decision": result.get("decision", {}),
        "metrics": result["metrics"],
        "retrieved_memories": len(
            result["diagnosis"].get("memories", [])
        ),
        "execution_trace": result.get(
            "execution_trace", []
        ),
        "memory_error": result.get("memory_error"),
        "agents": {
            name: {
                "model": run.get("model"),
                "llm_called": run.get(
                    "llm_called", True
                ),
                "input_tokens": run.get("input_tokens"),
                "output_tokens": run.get("output_tokens"),
                "total_tokens": run.get("total_tokens"),
                "execution_time": run.get(
                    "execution_time"
                ),
                "source": run.get("source", "gemini")
            }
            for name, run in runs.items()
        }
    }

    with METRICS_FILE.open(
        "a",
        encoding="utf-8"
    ) as file:
        file.write(
            json.dumps(
                record,
                default=str
            ) + "\n"
        )

    return record