import argparse
import json

from services.memory_immune import (
    MemoryImmuneSystem,
    FAILURE_THRESHOLD
)


class KnowledgeTimeMachine:

    def __init__(self, immune):
        self.immune = immune

    def calculate_state(self, history):
        successes = 0
        failures = 0
        incompatibilities = 0
        consecutive_failures = 0
        quarantined = False

        for entry in history:
            event = entry["event"]

            if event == "validated":
                successes += 1

                if not quarantined:
                    consecutive_failures = 0

            elif event == "failed":
                failures += 1
                consecutive_failures += 1

                if consecutive_failures >= FAILURE_THRESHOLD:
                    quarantined = True

            elif event == "incompatible":
                incompatibilities += 1

            elif event == "restored":
                consecutive_failures = 0
                quarantined = False

        if quarantined:
            state = "quarantined"
        elif consecutive_failures:
            state = "watchlist"
        else:
            state = "active"

        trust_score = (
            (successes + 1)
            / (successes + failures + 2)
        )

        return {
            "state": state,
            "successes": successes,
            "failures": failures,
            "incompatibilities": incompatibilities,
            "consecutive_failures": consecutive_failures,
            "trust_score": round(trust_score, 4),
            "total_events": len(history)
        }

    def get_timeline(self, memory_id):
        history = self.immune.get_history(memory_id)

        timeline = [{
            "position": 0,
            "event": "initial",
            "timestamp": None,
            "reason": "Initial reliability state",
            "health": self.calculate_state([])
        }]

        for index, entry in enumerate(history, start=1):
            snapshot = self.calculate_state(
                history[:index]
            )

            timeline.append({
                "position": index,
                "event_id": entry["id"],
                "run_id": entry["run_id"],
                "event": entry["event"],
                "timestamp": entry["created_at"],
                "reason": entry["reason"],
                "health": snapshot
            })

        return {
            "memory_id": memory_id,
            "datapack_id": self.immune.datapack_id,
            "total_events": len(history),
            "timeline": timeline
        }

    def get_snapshot(self, memory_id, position):
        timeline = self.get_timeline(memory_id)

        if type(position) is not int:
            raise ValueError(
                "Position must be an integer"
            )

        if not 0 <= position < len(timeline["timeline"]):
            raise ValueError(
                "Invalid timeline position"
            )

        return timeline["timeline"][position]

    def compare_snapshots(
        self,
        memory_id,
        first_position,
        second_position
    ):
        timeline = self.get_timeline(memory_id)

        snapshots = timeline["timeline"]

        for position in [
            first_position,
            second_position
        ]:
            if (
                type(position) is not int
                or not 0 <= position < len(snapshots)
            ):
                raise ValueError(
                    "Invalid timeline position"
                )

        first = snapshots[first_position]
        second = snapshots[second_position]

        before = first["health"]
        after = second["health"]

        return {
            "memory_id": memory_id,
            "from_position": first_position,
            "to_position": second_position,
            "before": before,
            "after": after,
            "state_changed": (
                before["state"] != after["state"]
            ),
            "trust_change": round(
                after["trust_score"]
                - before["trust_score"],
                4
            ),
            "success_change": (
                after["successes"]
                - before["successes"]
            ),
            "failure_change": (
                after["failures"]
                - before["failures"]
            )
        }

    def get_datapack_overview(self):
        memories = self.immune.get_all_health()

        return {
            "datapack_id": self.immune.datapack_id,
            "tracked_memories": len(memories),
            "active": sum(
                m["state"] == "active"
                for m in memories
            ),
            "watchlist": sum(
                m["state"] == "watchlist"
                for m in memories
            ),
            "quarantined": sum(
                m["state"] == "quarantined"
                for m in memories
            ),
            "total_validations": sum(
                m["successes"]
                for m in memories
            ),
            "total_failures": sum(
                m["failures"]
                for m in memories
            ),
            "total_incompatibilities": sum(
                m["incompatibilities"]
                for m in memories
            ),
            "memories": memories
        }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--datapack-id",
        required=True
    )

    parser.add_argument("--memory-id")
    parser.add_argument("--position", type=int)

    parser.add_argument(
        "--compare",
        type=int,
        nargs=2
    )

    args = parser.parse_args()

    if (
        args.position is not None
        and args.compare is not None
    ):
        parser.error(
            "Choose either --position or --compare"
        )

    if (
        args.position is not None
        or args.compare is not None
    ) and not args.memory_id:
        parser.error("--memory-id is required")

    immune = MemoryImmuneSystem(
        args.datapack_id
    )

    machine = KnowledgeTimeMachine(immune)

    if not args.memory_id:
        result = machine.get_datapack_overview()

    elif args.position is not None:
        result = machine.get_snapshot(
            args.memory_id,
            args.position
        )

    elif args.compare is not None:
        result = machine.compare_snapshots(
            args.memory_id,
            args.compare[0],
            args.compare[1]
        )

    else:
        result = machine.get_timeline(
            args.memory_id
        )

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()