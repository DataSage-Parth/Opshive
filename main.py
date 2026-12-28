import asyncio
import json

from agents.orchestrator import process_incident
from services.feedback_service import submit_feedback
from services.metrics_service import save_metrics


async def main():
    print("=" * 60)
    print("OpsHive v0.4 - Continuous Learning")
    print("=" * 60)

    while True:
        print("\n1. Report an incident")
        print("2. Exit")

        choice = input("\nSelect option: ").strip()

        if choice == "2":
            print("Exiting OpsHive.")
            break

        if choice != "1":
            print("Invalid option.")
            continue

        incident = input(
            "\nDescribe your incident: "
        ).strip()

        if not incident:
            print("Incident cannot be empty.")
            continue

        try:
            result = await process_incident(incident)

            from services.capture import capture_analysis
            print("Meko capture", await capture_analysis(result))
            save_metrics(result)

            print("\n" + "=" * 60)
            print("DIAGNOSIS")
            print("=" * 60)

            print(
                result["diagnosis"]["diagnosis"]["response"]
            )

            print("\n" + "=" * 60)
            print("PROPOSED RESOLUTION")
            print("=" * 60)

            print(result["resolution"]["response"])

            print("\n" + "=" * 60)
            print("AI VERIFICATION REVIEW")
            print("=" * 60)

            print(result["verification"]["response"])

            print("\nPERFORMANCE METRICS")

            print(json.dumps(
                result["metrics"],
                indent=2
            ))

            print("\nRetrieved trusted memories:",
                  len(result["diagnosis"]["memories"]))

            feedback = input(
                "\nDid you actually test the solution "
                "and did it work? (yes/no/skip): "
            ).strip().lower()

            if feedback == "yes":
                cause = input(
                    "Confirmed root cause: "
                ).strip()

                fix = input(
                    "Actual successful fix: "
                ).strip()

                evidence = input(
                    "Verification evidence: "
                ).strip()

                record = await submit_feedback(
                    incident=incident,
                    worked=True,
                    confirmed_cause=cause,
                    successful_fix=fix,
                    evidence=evidence
                )

                if record["memory_status"] == "stored":
                    print(
                        "\nVerified solution stored in Meko."
                    )
                else:
                    print(
                        "\nFeedback saved locally. "
                        "Meko storage not confirmed."
                    )

            elif feedback == "no":
                notes = input(
                    "What went wrong? "
                ).strip()

                await submit_feedback(
                    incident=incident,
                    worked=False,
                    notes=notes
                )

                print("\nFailed resolution recorded.")

            else:
                print("\nFeedback skipped.")

        except Exception as error:
            print(
                f"\nOperation failed: "
                f"{type(error).__name__}"
            )


if __name__ == "__main__":
    asyncio.run(main())