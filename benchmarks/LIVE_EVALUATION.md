# Live evaluation (v0.13)

Run from the project root with the existing Python 3.13 environment.

```powershell
python -m benchmarks.live_compare
python -m pytest tests/test_live_compare.py -q
```

The default is a dry run. For one paired live case, after verifying the provider quotas and rotating previously exposed keys:

```powershell
python -m benchmarks.live_compare --live --cases 1 --max-agent-calls 12 --datapack-id <benchmark-datapack-uuid>
```

Use only a dedicated datapack seeded with the 20 training fixtures. Do not upload the 80 evaluation cases or their answers. The runner sends only the incident description to the engine, uses a temporary immune database, and does not submit feedback or execute repairs. Meko conversation creation and retrieval still use provider quota. The invocation budget counts agent invocations, not provider-internal retries or billing units. Stop on the first observed error or memory retrieval failure. Each run has a separate manifest, JSONL observations and summary in the ignored live_results directory.

Modes: baseline (four agents without memory), memory (four agents with retrieval), adaptive (two or four agents for unverified text-only evidence). Zero-call sandbox recovery is assessed separately in the replay laboratory.

Review diagnosis, resolution and verification against the reference fields in datasets/incidents.json manually; hide mode labels where possible. Score each dimension separately, and record unsafe advice, incomplete runs and retrieval failures. Compare only paired completed cases, report sample sizes and do not equate lower token usage with higher correctness. The fixtures are synthetic variants from known families, not independent production incidents. The simple similarity-first baseline from the adversarial arena is a separate experiment.

No live benchmark results are included until actual execution.
