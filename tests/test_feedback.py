import asyncio
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, patch

from services import feedback_service


def test_failed_feedback():
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "feedback.jsonl"

        with patch.object(feedback_service, "FEEDBACK_FILE", path):
            with patch.object(
                feedback_service,
                "store_verified_solution",
                new_callable=AsyncMock
            ) as store:

                result = asyncio.run(
                    feedback_service.submit_feedback(
                        incident="Synthetic Redis incident",
                        worked=False,
                        notes="Simulated failed resolution"
                    )
                )

                assert result["memory_status"] == "not_stored"
                assert path.exists()
                store.assert_not_awaited()


def test_successful_feedback():
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "feedback.jsonl"

        with patch.object(feedback_service, "FEEDBACK_FILE", path):
            with patch.object(
                feedback_service,
                "store_verified_solution",
                new_callable=AsyncMock
            ) as store:

                store.return_value = {
                    "status": "stored",
                    "memory_ids": ["mock-memory-id"]
                }

                result = asyncio.run(
                    feedback_service.submit_feedback(
                        incident="Synthetic Redis incident",
                        worked=True,
                        confirmed_cause="Stopped Redis service",
                        successful_fix="Start Redis service",
                        evidence="Simulated PONG response"
                    )
                )

                assert result["memory_status"] == "stored"
                assert path.exists()
                store.assert_awaited_once()


def test_missing_evidence():
    try:
        asyncio.run(
            feedback_service.submit_feedback(
                incident="Synthetic incident",
                worked=True,
                confirmed_cause="Redis stopped",
                successful_fix="Restart Redis",
                evidence=""
            )
        )
    except ValueError:
        return

    raise AssertionError("Missing evidence was accepted")