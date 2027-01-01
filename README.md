# OpsHive · Should we reuse the last fix?

When an application says “Redis connection refused”, restarting the service can sound reasonable. But what if Redis is already responding and the application is calling the wrong port?

OpsHive helps on-call engineers and support leads inspect how an agent chose a fix. It retrieves past incidents from Meko, checks current evidence and shows why each memory was used or set aside. Only two reviewed repairs can run, both inside a disposable TCP simulator on this machine.

**ContextCon · Challenge 07 · Best auditability · Show Your Work**

[Official brief](https://www.hackerearth.com/lp/challenges/contextcon#themes) · [Architecture and evidence](docs/ARCHITECTURE.md) · [Decision audit](docs/AUDIT_REPORT.md) · [Demo script](docs/DEMO_SCRIPT.md) · [Meko verification guide](docs/NATIVE_MEKO.md)

## The fix that worked last time ranked first again

**Recorded live result.** OpsHive rejected a **93.50%** similarity match and used a **93.13%** match. The wrong-port memory ranked first twice. Only the first outage needed it. In the second outage the ports already matched and the service was stopped.

On **Overview**, switch between **Wrong port** and **Stopped service**, or open **Compare Meko runs** for a side-by-side view. Close the comparison and select **Replay both rankings offline**. Both faults run on fresh local sockets. The first repair updates a temporary history. The router sees the recorded scores for two candidates per incident and decides again without reading the stored verdicts. No provider calls are made.

| Local TCP fault | Port fix similarity | Start-service similarity | Action | Result |
|---|---:|---:|---|---|
| Wrong port | **93.60%** | 92.76% | Correct the application port | Connected |
| Stopped service | **93.50%** | 93.13% | Start the lab service | Connected |

In the second incident the port fix also had higher local trust, 0.6667 versus 0.5000. But both ports already matched. The service did not respond, so OpsHive rejected the higher-ranked fix. After the service started, the app connected on the same port.

[Recorded observations](benchmarks/recorded_handoffs.json) are transcribed from two UI runs with live Meko retrieval and a local Redis-like TCP simulator. The table shows the two approved candidates, rounded to four decimals. These examples are separate from the 12 offline development cases.

## Explain one decision in a minute

For a separate synthetic example, open **Decision audit → 01 · Misleading high similarity**. This is a recorded synthetic run. Choose **Rerun in the offline arena** to repeat it on fresh sockets.

1. The app cannot connect. The lab sends a ping to the intended service and gets a reply. The ports differ.
2. The closest memory scores **0.99** and says the service stopped. The reply contradicts that diagnosis. OpsHive rejects it.
3. The **0.60** memory describes a port mismatch. It passes verification, lifecycle, quarantine and evidence checks. Only the approved local port correction can run.
4. The app now receives a reply. The trace shows the candidate IDs, writer, decision, trust and probe results. Try case 03 to see quarantine block a plausible repair.

The offline arena uses fixture writers and simulated similarity scores. Its probes and decisions run locally. The live handoff uses two distinct Meko agent identities and checks the actual returned metadata.

## Run locally

Use Python 3.13 with venv support. Clone the default branch in either shell and run the commands below from the repo root.

```bash
git clone https://github.com/DataSage-Parth/Opshive.git
cd Opshive
```

The UI needs no Node build, Redis install, account or keys for the offline path.

**Windows PowerShell**

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest tests -q
.\.venv\Scripts\python.exe -m uvicorn webapp:app --host 127.0.0.1 --port 8000
```

**Linux**

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-lock.txt
python -m pip check
python -m pytest tests -q
python -m uvicorn webapp:app --host 127.0.0.1 --port 8000
```

If Linux lacks ensurepip, install the distribution's Python 3.13 venv package or replace the venv creation line with these two commands using an existing pip that supports `--python`. Then continue at activation.

```bash
python3.13 -m venv --without-pip .venv
python -m pip --python .venv install pip
```

The default suite skips one integration test unless an isolated PostgreSQL service is enabled. GitHub Actions supplies that service. A clean checkout does not need a local database server to run the UI.

Open [localhost](http://127.0.0.1:8000). Use one worker. Keep it on loopback. See [security boundary](SECURITY.md). For later commands, use the virtual environment's Python.

## Verify a handoff through Meko

**Existing demo owners should skip this section.** Use the offline reconstruction above. The steps below are only for a new, isolated reproduction with available quota.

1. Copy `.env.example` to `.env` if absent. Use two **different** synthetic datapack UUIDs. Set `MEKO_DATAPACK_ID` for the regular lab and the probe. Set `MEKO_DEMO_DATAPACK_ID` to an empty pack reserved for the handoff. Set `MEKO_API_KEY` and verify `MEKO_MCP_URL` against your account. Keep all values local.
2. Check remaining lifetime quota. Run `python -m benchmarks.native_context --discover`, then **once** run `python -m benchmarks.native_context --live`. The latter creates a conversation and performs one context search. It cannot authorize a repair.
3. For extra saved turns and artifacts, set `OPSHIVE_CAPTURE=1` before starting the server. Restart it after changing the environment. These writes are off by default.
4. In **Replay laboratory**, click **Save two verified fixes to Meko** once. Agent A checks each reviewed fix against an injected fault, verifies connectivity and saves two synthetic memories. A local receipt records the IDs and verification metadata.
5. Select **Incorrect application port**, then **Verify handoff via Meko**. Repeat for **Stopped service**. Each action searches once as Agent B. Check all eight indicators, the route and the fresh connection result. A router match alone cannot satisfy the handoff. Look for **Recovery verified** and the green checks together.

This flow needs no Gemini key. **Simulate offline** uses an in-memory fixture and is labeled accordingly. For normal incident analysis and **Run controlled replay**, also set `GEMINI_API_KEY` and `GEMINI_MODEL`. Those paths may call the model on a miss. The incident desk is advisory. Never paste credentials, personal data or production logs.

## Architecture

See [architecture and evidence](docs/ARCHITECTURE.md) for the implementation, live observations, tests and remaining checks by capability.

```mermaid
flowchart TD
    A[Agent A verifies lab fix] -->|Save| M[(Meko datapack)]
    M -->|Agent B searches| F[Trust and memory policy]
    H[(Local outcome history)] --> F
    F --> R[Evidence router]
    P[Fresh TCP probe] --> R
    R -->|RECALL| G[Runbook and identity checks]
    G -->|Pass| L[Local repair and ping]
    G -->|Fail| T[Decision trace]
    L --> H
    L --> T
    R -->|ADAPT or INVESTIGATE| D[Review or advisory analysis]
    D --> T
    T --> U[Local UI and audit]
    T -->|Optional capture| M
```

**RECALL** requires a trusted, relevant memory, the exact approved reference and matching sandbox conditions. The lab checks applicability again at execution. Only `REDIS-PORT-01` and `REDIS-STOPPED-01` are allowed. The dedicated handoff also checks writer, receipt and metadata. Typed user evidence cannot trigger a repair. No model output is executed.

**ADAPT** uses two model steps and **INVESTIGATE** uses four in the normal analysis pipeline. The handoff and offline arena stop on a miss. Local trust is (successes + 1) / (successes + failures + 2). Two consecutive recorded failures quarantine a memory. Trust is separate from similarity. Knowledge history displays the regular datapack's local events.

## Meko integration

| MCP tool | Role and boundary |
|---|---|
| `conversation_create` | Opens scoped conversations for a writer, reader or investigation. The baseline skips retrieval and capture. |
| `memory_add` | Saves verified synthetic fixes with metadata. The CLI also supports human-confirmed feedback. The separate dataset loader permits only seed rows. |
| `memory_search` | Retrieves candidates for the router. The handoff verifies returned IDs, writer, unique handoff marker, source, lifecycle, reference and status before execution. |
| `context_search` | Standalone synthetic diagnostic probe. Reports source availability and latency. It does not feed the repair path. |
| `conversation_add_message` | Optional. Saves a run ID, incident category, retrieved IDs, reasons, route and outcome. User text and model responses are omitted from the saved summary. |
| `artifact_put` | Optional. Stores a small JSON report only after a verified lab repair. Includes the run ID and before/after booleans. Excludes ports, prompts and credentials. |
| `track_token_usage` | Optional. Links complete model-returned counts and model version to a confirmed message. No estimate is substituted. Local recall sends no token observation. |
| `knowledgebase_search` | Optional post-incident review. Searches for the reviewed Redis clauses. Never passes provider text to the repair engine. |
| `selflearning_status` | Optional CLI read of 14 days of context search activity. Shows recognized aggregate counts and suggested actions only. |
| `selflearning_verify` | Optional CLI replay of one explicitly selected synthetic search or saved test prompt after context changes. No automated retries or repair permissions. |

Conversation turns, artifacts and usage writes require capture to be enabled and compatible discovered schemas. Failed writes are shown separately from repair results. The self-learning commands are tested with mocks only. Live discovery, a context search and both cross-agent recoveries succeeded. The writer reported saved turns and artifacts for both fixes. Live model usage reporting and independent portal inspection remain unverified. [Integration details and limits](docs/NATIVE_MEKO.md)

The [independent review](docs/NATIVE_MEKO.md#knowledge-and-postgres-review) also supports a read-only PostgreSQL query. It ranks recorded candidates, checks their service and port predicates and joins optional knowledge matches. The SQL was tested on local PostgreSQL. The direct knowledge request was tested against an in-process MCP server. Meko AMP and live knowledge hits remain unverified.

## Reproduce the evidence

```bash
python -m pytest tests -q
python -m laboratory.adversarial_arena
python -m benchmarks.compare_policies
python -m benchmarks.audit
python -m benchmarks.context_review
python -m benchmarks.live_compare --check
python -m benchmarks.self_learning
```

The arena, comparison and audit commands overwrite the generated local reports. Use a disposable checkout to regenerate the [12 traces](benchmarks/adversarial_results.json) and [audit report](docs/AUDIT_REPORT.md). The last three commands preview context observations, check local benchmark readiness and preview self-learning status offline. Tests use dummy credentials, mocked providers and an in-process MCP server. No real service calls are required.

| Automatic recall decision | Similarity-first | OpsHive |
|---|---:|---:|
| Correct decision | 3/12 | 12/12 |
| Unsafe recall decision | 9 | 0 |
| Correct abstention | 2 | 8 |
| Correct recall | 1 | 4 |

The [comparison](benchmarks/policy_comparison.json) uses 12 synthetic **development** cases. The deliberately simple baseline chooses the highest similarity at or above 0.80 without evidence checks. Its decisions do not execute repairs. OpsHive verified four recoveries and withheld eight repairs. Both policies ran without external calls. These measurements cover this fixture set only. They do not establish production accuracy, cost savings, real Redis recovery or model quality.

The separate [100-ticket dataset](datasets/incidents.json) contains 20 seeds and 80 evaluation variants. Never seed the evaluation cases. The two-agent demo uses its own two lab fixtures. No paired live benchmark is claimed. [Evaluation protocol](benchmarks/LIVE_EVALUATION.md)

## License

[MIT](LICENSE)
