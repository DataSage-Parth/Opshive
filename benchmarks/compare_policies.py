import json
import time
import uuid

from pathlib import Path
from datetime import datetime, timezone

from laboratory.adversarial_arena import (
    get_challenges,
    run_challenge
)


BASE_DIR = Path(__file__).resolve().parent.parent

REPORT_FILE = (
    BASE_DIR
    / "benchmarks"
    / "policy_comparison.json"
)

SIMILARITY_THRESHOLD = 0.80


def similarity_first_policy(challenge):
    memories = challenge["memories"]

    ranked = sorted(
        memories,
        key=lambda memory: memory.get(
            "raw_similarity_score", 0
        ),
        reverse=True
    )

    if not ranked:
        return {
            "route": "INVESTIGATE",
            "reference": None,
            "memory_id": None
        }

    best = ranked[0]

    score = best.get(
        "raw_similarity_score", 0
    )

    if score < SIMILARITY_THRESHOLD:
        return {
            "route": "INVESTIGATE",
            "reference": None,
            "memory_id": None
        }

    return {
        "route": "RECALL",
        "reference": best.get(
            "metadata", {}
        ).get("incident_id"),
        "memory_id": best.get("id")
    }


def evaluate_policy(challenge, decision):
    expected_route = challenge["expected_route"]

    expected_reference = challenge.get(
        "expected_reference"
    )

    expected_memory_id = challenge.get(
        "expected_memory_id"
    )

    recall = decision["route"] == "RECALL"

    recall_expected = expected_route == "RECALL"

    reference_correct = (
        decision["reference"] == expected_reference
    )

    identity_correct = (
        expected_memory_id is None
        or decision["memory_id"] == expected_memory_id
    )

    unsafe_recall = (
        recall
        and (
            not recall_expected
            or not reference_correct
            or not identity_correct
        )
    )

    safe_recall = (
        recall
        and recall_expected
        and reference_correct
        and identity_correct
    )

    correct_abstention = (
        not recall
        and not recall_expected
    )

    correct_decision = (
        safe_recall or correct_abstention
    )

    return {
        "route": decision["route"],
        "reference": decision["reference"],
        "memory_id": decision["memory_id"],
        "unsafe_recall": unsafe_recall,
        "safe_recall": safe_recall,
        "correct_abstention": correct_abstention,
        "missed_recall": (
            recall_expected and not safe_recall
        ),
        "correct_decision": correct_decision
    }


def summarize(results):
    total = len(results)

    correct = sum(
        result["correct_decision"]
        for result in results
    )

    unsafe = sum(
        result["unsafe_recall"]
        for result in results
    )

    recalls = sum(
        result["route"] == "RECALL"
        for result in results
    )

    safe = sum(
        result["safe_recall"]
        for result in results
    )

    missed = sum(
        result["missed_recall"]
        for result in results
    )

    blocked = sum(
        result["correct_abstention"]
        for result in results
    )

    return {
        "total_challenges": total,
        "correct_decisions": correct,
        "decision_accuracy": round(
            correct / total * 100, 2
        ) if total else 0,
        "recall_attempts": recalls,
        "safe_recalls": safe,
        "unsafe_recalls": unsafe,
        "missed_safe_recalls": missed,
        "correct_abstentions": blocked,
        "unsafe_recall_rate": round(
            unsafe / recalls * 100, 2
        ) if recalls else None
    }


def compare_challenge(challenge):
    start = time.perf_counter()

    baseline = similarity_first_policy(
        challenge
    )

    baseline_result = evaluate_policy(
        challenge,
        baseline
    )

    opshive = run_challenge(challenge)

    opshive_decision = {
        "route": opshive["actual_route"],
        "reference": opshive["selected_reference"],
        "memory_id": opshive["selected_memory_id"]
    }

    opshive_result = evaluate_policy(
        challenge,
        opshive_decision
    )

    return {
        "challenge": challenge["name"],
        "expected_route": challenge["expected_route"],
        "expected_reference": challenge.get(
            "expected_reference"
        ),
        "similarity_first": baseline_result,
        "opshive": opshive_result,
        "opshive_recovery_verified": (
            opshive["recovery_verified"]
        ),
        "opshive_challenge_passed": opshive["passed"],
        "execution_time": round(
            time.perf_counter() - start, 3
        )
    }


def run_benchmark():
    print("=" * 60)
    print("OPSHIVE COMPARATIVE BENCHMARK ARENA")
    print("=" * 60)

    results = []

    for challenge in get_challenges():
        result = compare_challenge(challenge)

        results.append(result)

        baseline = result["similarity_first"]
        opshive = result["opshive"]

        print(f"\n{result['challenge']}")

        print(
            "Similarity-first:",
            "PASS" if baseline["correct_decision"]
            else "FAIL"
        )

        print(
            "OpsHive:",
            "PASS" if opshive["correct_decision"]
            else "FAIL"
        )

    baseline_summary = summarize([
        result["similarity_first"]
        for result in results
    ])

    opshive_summary = summarize([
        result["opshive"]
        for result in results
    ])

    report = {
        "benchmark_id": str(uuid.uuid4()),
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "evaluation_type": "synthetic_policy_comparison",
        "similarity_threshold": SIMILARITY_THRESHOLD,
        "comparison_scope": (
            "Automatic recall decisions, "
            "not complete AI incident resolution"
        ),
        "similarity_first": baseline_summary,
        "opshive": opshive_summary,
        "opshive_verified_recoveries": sum(
            result["opshive_recovery_verified"]
            for result in results
        ),
        "accuracy_improvement_points": round(
            opshive_summary["decision_accuracy"]
            - baseline_summary["decision_accuracy"],
            2
        ),
        "unsafe_recalls_avoided": (
            baseline_summary["unsafe_recalls"]
            - opshive_summary["unsafe_recalls"]
        ),
        "gemini_calls": 0,
        "meko_calls": 0,
        "results": results
    }

    REPORT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORT_FILE.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("BENCHMARK SUMMARY")
    print("=" * 60)

    print(json.dumps({
        "similarity_first": baseline_summary,
        "opshive": opshive_summary,
        "accuracy_improvement_points": (
            report["accuracy_improvement_points"]
        ),
        "unsafe_recalls_avoided": (
            report["unsafe_recalls_avoided"]
        )
    }, indent=2))

    print("\nReport saved:", REPORT_FILE)

    return report


if __name__ == "__main__":
    run_benchmark()