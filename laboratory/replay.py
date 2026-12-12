import argparse
import asyncio
import json
import time

from pathlib import Path
from datetime import datetime, timezone

from laboratory.redis_lab import RedisLab

from services.memory_immune import MemoryImmuneSystem

from services.immune_integration import (
    record_repair_outcome
)


BENCHMARK_DATAPACK_ID = (
    "af23cd87-1f67-4597-9a7f-4b9ab0ada01b"
)

BASE_DIR = Path(__file__).resolve().parent.parent

REPLAY_FILE = (
    BASE_DIR
    / "benchmarks"
    / "replay_results.jsonl"
)


def save_replay(report):
    REPLAY_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with REPLAY_FILE.open(
        "a",
        encoding="utf-8"
    ) as file:
        file.write(
            json.dumps(
                report,
                default=str
            ) + "\n"
        )


async def replay_incident(scenario):
    from agents.orchestrator import process_incident
    from services import meko_client

    original_datapack = meko_client.DATAPACK_ID

    meko_client.DATAPACK_ID = BENCHMARK_DATAPACK_ID

    start = time.perf_counter()

    try:
        immune = MemoryImmuneSystem(
            BENCHMARK_DATAPACK_ID
        )

        with RedisLab(scenario) as lab:

            print("\n" + "=" * 60)
            print("OPSHIVE INCIDENT REPLAY LABORATORY")
            print("=" * 60)

            print("\n[1] Injecting failure:", scenario)

            before = lab.probe()

            print("\n[2] Actual diagnostic evidence")
            print(json.dumps(before, indent=2))

            incident = lab.describe_incident()

            print("\n[3] Running adaptive intelligence")

            result = await process_incident(
                incident=incident,
                mode="adaptive",
                evidence=before,
                evidence_source="sandbox",
                immune_system=immune
            )

            route = result["route"]
            decision = result["decision"]

            reference = decision.get(
                "incident_reference"
            )

            print("\n[4] Routing decision")

            print("Route:", route)
            print("Memory reference:", reference)
            print("Reason:", decision["reason"])

            print("\nMemory evaluation trace:")

            print(json.dumps(
                decision.get(
                    "memory_evaluations", []
                ),
                indent=2
            ))

            print("\nProposed resolution:")
            print(result["resolution"]["response"])

            repaired = False
            repair_executed = False
            repair_error = None

            if route == "RECALL":

                print("\n[5] Executing allowlisted repair")

                try:
                    after = lab.apply_runbook(
                        reference
                    )

                    repair_executed = True

                    repaired = (
                        after.get(
                            "application_connected"
                        ) is True
                    )

                except (RuntimeError, ValueError) as error:
                    repair_error = str(error)
                    after = lab.probe()

            else:

                print(
                    "\n[5] Automatic repair skipped. "
                    "AI-generated commands are not executed."
                )

                after = lab.probe()

            print("\n[6] Post-execution evidence")
            print(json.dumps(after, indent=2))

            print("\n[7] Updating memory immune system")

            try:
                immune_outcome = record_repair_outcome(
                    immune=immune,
                    decision=decision,
                    before=before,
                    after=after,
                    repair_executed=repair_executed,
                    repair_error=repair_error,
                    run_id=result["run_id"]
                )

            except Exception as error:
                immune_outcome = {
                    "recorded": False,
                    "reason": type(error).__name__
                }

            print(json.dumps(
                immune_outcome,
                indent=2
            ))

            report = {
                "run_id": result["run_id"],
                "timestamp": datetime.now(
                    timezone.utc
                ).isoformat(),
                "scenario": scenario,
                "datapack_id": BENCHMARK_DATAPACK_ID,
                "route": route,
                "memory_id": decision.get(
                    "memory_id"
                ),
                "memory_reference": reference,
                "routing_reason": decision["reason"],
                "memory_evaluations": decision.get(
                    "memory_evaluations", []
                ),
                "before": before,
                "after": after,
                "repair_executed": repair_executed,
                "recovery_verified": repaired,
                "repair_error": repair_error,
                "immune_outcome": immune_outcome,
                "immune_system": result[
                    "immune_system"
                ],
                "metrics": result["metrics"],
                "execution_trace": result[
                    "execution_trace"
                ],
                "total_replay_time": round(
                    time.perf_counter() - start, 3
                )
            }

            save_replay(report)

            print("\n" + "=" * 60)
            print("REPLAY REPORT")
            print("=" * 60)

            print(json.dumps(
                report,
                indent=2
            ))

            print(
                "\nReplay results saved to:",
                REPLAY_FILE
            )

            return report

    finally:
        meko_client.DATAPACK_ID = original_datapack


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--scenario",
        choices=[
            "service_stopped",
            "wrong_port"
        ],
        required=True
    )

    args = parser.parse_args()

    asyncio.run(
        replay_incident(args.scenario)
    )


if __name__ == "__main__":
    main()