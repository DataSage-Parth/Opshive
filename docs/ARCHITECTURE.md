# How OpsHive explains a repair

The question for an on-call engineer is whether an earlier fix applies **now**. The decision has two independent inputs. Meko returns the earlier incident and its provenance. A disposable local TCP lab observes the current failure. A match on one side alone is insufficient.

```mermaid
flowchart TD
    A[Verifier agent] -->|Tests two lab repairs| M[(Meko demo datapack)]
    M -->|Search from a new conversation| B[Router agent]
    B --> I{Identity and policy checks}
    H[(SQLite outcome history)] --> I
    I -->|Eligible| E{Evidence matches}
    P[Local TCP probe] --> E
    E -->|Yes| L[Allowlisted lab repair]
    L --> V[Probe again]
    V --> H
    V --> D[Decision trace]
    I -->|No| D
    E -->|No| D
    D --> U[Local UI]
    D -->|Optional summary and verified artifact| M
```

## What happened in the second incident

**Recorded live evidence.** On 28 December 2026 the application was disconnected. Its port and the intended port matched. The simulator service was stopped. The router rejected the 93.50% port fix and used the 93.13% start-service fix. Local trust also favored the rejected memory (0.6667 to 0.5000). The application reconnected on the unchanged port. These are similarities rounded from the displayed scores, not probabilities. The observation is specific to a controlled simulator.

**Tested reconstruction.** The overview shows the recorded handoffs. **Compare Meko runs** opens a side-by-side view. Back on the overview, **Replay both rankings offline** creates fresh local fixtures and a temporary SQLite ledger. Each incident gets a new probe. The first outcome updates trust for the next decision. Only the two approved candidates are reconstructed, using recorded similarity scores. Saved verdicts, trust and probe readings cannot feed the new decisions. No Meko or Gemini credentials are needed. The exported [audit](AUDIT_REPORT.md) contains the recorded observations and a separate twelve-case synthetic audit. A new reconstruction does not overwrite either.

## Capability and evidence matrix

Live means an observed provider interaction on the entrant's machine. Recorded means a sanitized transcription from that UI. A mock checks the request or response contract. Unverified items have no live confirmation.

| Capability | Implementation | Strongest evidence | Limit or remaining check |
|---|---|---|---|
| Conversations | [handoff](../laboratory/handoff.py) opens distinct sessions. [capture](../services/capture.py) sends the decision summary with conversation_add_message. | Live, recorded writer receipts for both fixes and the first reader's saved turn | Inspect the saved turn in Meko to confirm its contents. No screenshot of the second reader receipt. |
| Memory | [handoff](../laboratory/handoff.py) uses memory_add and memory_search. [policy](../services/memory_policy.py) filters candidates. | Live, recorded two saves and two reader traces. All eight checks visible for the first reader. | Two synthetic faults only. The current UI recording omits private identifiers. |
| Learning | [local outcome history](../services/memory_immune.py) updates trust and quarantine. [self-learning CLI](../benchmarks/self_learning.py) calls selflearning_status or selflearning_verify. | Recorded change from 0.5000 to 0.6667. Native calls validated against discovered schemas and mocked. | Native improvement unverified. It requires a changed source and a replay of a context_search log in the same pack. |
| Knowledge | [review CLI](../benchmarks/context_review.py) searches for the [lab reference](../knowledge/redis-lab.txt) using knowledgebase_search. | In-process MCP test with a document and a scoped conversation. Standalone context_search completed live with mid quality. | Direct live knowledge hits unverified. The original live context summary had unknown bucket counts. |
| Artifacts | [capture](../services/capture.py) uses artifact_put only after successful repair and before/after validation. | Live, recorded saved statuses for both writer repairs and the first reader. | Independent artifact readback unverified. No ports or raw incident text in the artifact. |
| Decision tracing | [trace builder](../services/decision_trace.py), [router](../agents/adaptive_router.py), [report](../benchmarks/audit.py) | Two recorded live reader decisions and twelve offline synthetic traces, including reasons for rejection. | OpsHive explains the decision locally. A complete provider-side trace of every step is unverified. |
| Postgres blended with context | [SQL review](../benchmarks/context_review.sql) joins recorded memory rankings and observed states to evidence predicates and optional knowledge matches. | Tested on local PostgreSQL 16.2 with four recorded candidates and mock knowledge. | Meko AMP connectivity and a combined live knowledge/AMP run are unverified. No AMP provisioning or database writes. |
| Context sharing | [separate writer and reader](../laboratory/handoff.py) share the demo pack across conversations. | Recorded live transfer from opshive_lab_verifier to opshive_router. The first fix becomes the misleading match in the second trace. | Two distinct agent identities in one application. No claim of cross-organization deployment. |
| Token accounting | [capture](../services/capture.py) calls track_token_usage only with complete model counts and a confirmed message. | Mocked uploads. First live reader showed zero Gemini calls and tokens. | Live token upload, second reader counters and paired model results unverified. |

## Boundaries and reproduction

- The handoff compares one unique returned identity with its writer receipt. It checks the writer, incident reference, status, lifecycle, handoff marker, source and independent router selection. A mismatched or missing field prevents execution. Local trust uses a smoothed success rate. Two consecutive failures trigger quarantine.
- Only REDIS-PORT-01 and REDIS-STOPPED-01 have repair implementations. Neither user text, a high similarity, a knowledge hit, SQL output nor a model response can run a command. The incident desk is advisory. The normal analysis path may use Gemini. The handoff and offline reconstruction never do.
- [Context review](NATIVE_MEKO.md#knowledge-and-postgres-review) runs after the fact. Its parameterized SQL receives the recorded observations and per-clause booleans. It recomputes ranks and checks the two service/port predicates independently of the recorded decision. It does not assert a full trust or identity check. A missing source stays unknown. No SQL output returns to the router.
- [Run the suite](../README.md#run-locally) for a repeatable check. The [MCP transport test](../tests/test_mcp_transport.py) exercises the pinned SDK with an in-process server. [Reconstruction tests](../tests/test_recorded_handoffs.py) use real local sockets. [Postgres tests](../tests/test_context_review.py) include a deliberately altered verdict that must disagree with the observations.
