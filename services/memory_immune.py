import sqlite3

from pathlib import Path
from contextlib import closing
from datetime import datetime, timezone


BASE_DIR = Path(__file__).resolve().parent.parent
IMMUNE_DB = BASE_DIR / "datasets" / "memory_immune.db"

FAILURE_THRESHOLD = 2

VALID_EVENTS = {
    "validated",
    "incompatible",
    "failed",
    "restored"
}


class MemoryImmuneSystem:

    def __init__(self, datapack_id, db_path=None):
        self.datapack_id = datapack_id
        self.db_path = Path(db_path or IMMUNE_DB)

        self.db_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.initialize()

    def connect(self):
        connection = sqlite3.connect(
            self.db_path,
            timeout=10
        )

        connection.row_factory = sqlite3.Row

        return connection

    def initialize(self):
        with closing(self.connect()) as connection:
            with connection:
                connection.execute("""
                    CREATE TABLE IF NOT EXISTS memory_events (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        datapack_id TEXT NOT NULL,
                        memory_id TEXT NOT NULL,
                        run_id TEXT NOT NULL,
                        event TEXT NOT NULL,
                        reason TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        UNIQUE(datapack_id, memory_id, run_id)
                    )
                """)

    def record_event(
        self,
        memory_id,
        run_id,
        event,
        reason=""
    ):
        if not memory_id or not run_id:
            raise ValueError(
                "Memory ID and run ID are required"
            )

        if event not in VALID_EVENTS:
            raise ValueError("Invalid memory event")

        timestamp = datetime.now(
            timezone.utc
        ).isoformat()

        with closing(self.connect()) as connection:
            with connection:
                connection.execute("""
                    INSERT OR IGNORE INTO memory_events (
                        datapack_id,
                        memory_id,
                        run_id,
                        event,
                        reason,
                        created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    self.datapack_id,
                    memory_id,
                    run_id,
                    event,
                    reason,
                    timestamp
                ))

        return self.get_memory_health(memory_id)

    def get_history(self, memory_id):
        with closing(self.connect()) as connection:
            rows = connection.execute("""
                SELECT *
                FROM memory_events
                WHERE datapack_id = ?
                AND memory_id = ?
                ORDER BY id ASC
            """, (
                self.datapack_id,
                memory_id
            )).fetchall()

        return [dict(row) for row in rows]

    def get_memory_health(self, memory_id):
        history = self.get_history(memory_id)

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

        trust_score = (
            (successes + 1)
            / (successes + failures + 2)
        )

        if quarantined:
            state = "quarantined"

        elif consecutive_failures:
            state = "watchlist"

        else:
            state = "active"

        return {
            "memory_id": memory_id,
            "datapack_id": self.datapack_id,
            "state": state,
            "successes": successes,
            "failures": failures,
            "incompatibilities": incompatibilities,
            "consecutive_failures": consecutive_failures,
            "trust_score": round(trust_score, 4),
            "total_events": len(history)
        }

    def filter_memories(self, memories):
        accepted = []
        rejected = []

        for memory in memories:
            memory_id = memory.get("id")

            if not memory_id:
                rejected.append({
                    "memory": memory,
                    "reason": "Missing memory identity"
                })

                continue

            health = self.get_memory_health(memory_id)

            if health["state"] == "quarantined":
                rejected.append({
                    "memory": memory,
                    "reason": "Memory quarantined",
                    "health": health
                })

                continue

            accepted.append({
                **memory,
                "immune_health": health
            })

        return {
            "accepted": accepted,
            "rejected": rejected
        }

    def restore_memory(
        self,
        memory_id,
        run_id,
        reason
    ):
        if not reason.strip():
            raise ValueError(
                "Restoration requires a reason"
            )

        return self.record_event(
            memory_id,
            run_id,
            "restored",
            reason
        )

    def get_all_health(self):
        with closing(self.connect()) as connection:
            rows = connection.execute("""
                SELECT DISTINCT memory_id
                FROM memory_events
                WHERE datapack_id = ?
                ORDER BY memory_id
            """, (
                self.datapack_id,
            )).fetchall()

        return [
            self.get_memory_health(row["memory_id"])
            for row in rows
        ]