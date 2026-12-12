# OpsHive demonstration

## Before recording

Use the local command center, a dedicated synthetic datapack, and rotated credentials. Confirm the current regression suite passes. Close tabs or terminals containing credentials. Check provider quotas before a live replay.

## Demonstration sequence

1. **Problem:** Similar error messages can have different root causes. Reusing the highest-similarity memory can be unsafe.
2. **Overview:** Show the recorded 12-challenge synthetic comparison: 25% versus 100% correct recall-or-abstain decisions. Explain the deliberately simple baseline.
3. **Arena:** Select misleading high similarity. Execute the challenge and inspect the actual selected runbook, rejected alternatives and connectivity evidence. The arena does not call external APIs.
4. **Live replay:** Select incorrect application port. Inspect actual retrieval, routing and before/after evidence. If the result is RECALL with zero Gemini calls, explain why. If it is not, show the actual outcome rather than claiming success. Meko retrieval still consumes provider resources.
5. **Knowledge history:** Inspect the recorded reliability update and move the historical slider. Replay currently uses a fixed benchmark datapack; ensure the configured datapack matches it when viewing history.
6. **Conclusion:** OpsHive does not merely remember; it checks whether a memory is applicable and records evidence of outcomes.

## Claims to avoid

Do not claim universal accuracy, production Redis recovery, zero total provider cost, or independent held-out evaluation from the 12 synthetic challenges. A completed live benchmark is not proof of answer quality without review. Do not represent the conceptual architecture animation as real-time agent telemetry.

## Fallback

If live provider access fails, demonstrate the offline arena and show the committed reports explicitly labeled as recorded results. Keep the application on localhost; a screen recording can demonstrate the working prototype without exposing a public API.
