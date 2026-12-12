# OpsHive

**The incident intelligence engine that learns when not to use AI.**

OpsHive combines Meko shared memory, evidence-first routing and Gemini-powered technical investigation. Instead of treating semantic similarity as proof that a historical repair is applicable, it checks diagnostic evidence and memory reliability before reusing an approved runbook.

## Why OpsHive

- Adaptive execution: RECALL, ADAPT or INVESTIGATE according to available evidence.
- Memory Immune System: records repair outcomes, tracks trust and excludes quarantined knowledge.
- Knowledge Time Machine: reconstructs historical reliability states.
- Replay Laboratory: reproduces controlled local TCP connectivity faults and verifies allowlisted repairs.
- Adversarial Arena: challenges recall with misleading, outdated and unverified memories.
- Command center: FastAPI and lightweight JavaScript, without a separate frontend build.

## Recorded results

The committed December 1, 2026 reports compare automatic recall decisions on 12 synthetic development challenges.

| Metric | Similarity-first baseline | OpsHive |
|---|---:|---:|
| Correct decisions | 3/12 | 12/12 |
| Unsafe recalls | 9 | 0 |
| Correct abstentions | 2 | 8 |
| Safe recalls | 1 | 4 |

Four controlled local recoveries were verified. Both policy comparisons used zero Gemini and Meko calls. The baseline makes decisions only, without executing unsafe repairs. These are not independent production accuracy measurements or a comparison against commercial products.

Sources: [policy comparison](benchmarks/policy_comparison.json), [adversarial results](benchmarks/adversarial_results.json).

## Architecture

```mermaid
flowchart TD
    U[Incident or controlled fault] --> E[Diagnostic evidence]
    M[Meko shared memory] --> F[Memory policy and immunity]
    F --> R[Adaptive router]
    E --> R
    R -->|RECALL| L[Approved runbook in local lab]
    R -->|ADAPT or INVESTIGATE| G[Gemini agent pipeline]
    G --> A[Advisory resolution]
    L --> V[Connectivity verification]
    V --> H[Local reliability event history]
    H --> F
    H --> T[Knowledge Time Machine]
```

## Run locally

Use Python 3.13. From the repository root in PowerShell:

```powershell
py -3.13 -m venv venv
venv\Scripts\Activate.ps1
python -m pip install -r requirements-lock.txt
Copy-Item .env.example .env
```

Fill the local .env with your own credentials and a dedicated synthetic Meko datapack. Never commit credentials. Choose a Gemini model available to your account and quota.

```powershell
python -m uvicorn webapp:app --host 127.0.0.1 --port 8000
```

Before live replay, seed the dedicated synthetic datapack (replace the placeholder with its UUID):

```powershell
python -m datasets.seed_meko --apply --limit 20 --datapack-id YOUR_DATAPACK_UUID
python -m datasets.seed_meko --verify --limit 20 --datapack-id YOUR_DATAPACK_UUID
```

Open http://127.0.0.1:8000. The offline arena and recorded benchmark dashboard do not require live API requests. Incident analysis and live replay require provider configuration. See [security boundary](SECURITY.md).

## Reproduce the experiments

```powershell
python -m pytest tests/ -q
python -m laboratory.adversarial_arena
python -m benchmarks.compare_policies
python -m benchmarks.live_compare
```

The last command defaults to a dry run. See [live evaluation](benchmarks/LIVE_EVALUATION.md) for opt-in live experiments and [demo guide](docs/DEMO.md) for the presentation sequence.

The dataset contains 20 seed and 80 evaluation incidents. Never seed evaluation answers into Meko. The evaluation cases are synthetic variants, not independent production incidents.

## Safety boundary

This is a local single-user research prototype. No model-generated shell commands are automatically executed. The replay laboratory uses controlled TCP fixtures, not a production Redis deployment. Public hosting, tenant isolation and production-grade authentication are outside the current scope.
