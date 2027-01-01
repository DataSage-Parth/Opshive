# Verify the Meko integration

The local audit is reproducible without keys. A green offline run says nothing about the cloud account's schemas, indexing delay, permissions or remaining quota.

## What has been checked

The locked Python SDK was exercised with an in-process MCP test server. It served tool schemas, nested JSON responses, two memory writes, two independent searches, turns and artifacts. These are contract fixtures. The entrant's Windows run discovered all 11 tools requested by the probe. One live `context_search` returned `match_quality=mid` in 5.731 seconds with `repair_authorized=false`. This is one request, not a latency benchmark. It confirms the search call completed. The writer and reader results below were captured separately from the context probe.

### Two live handoffs on 28 December 2026

The writer `opshive_lab_verifier` reported saving two verified memories in Meko. For both, OpsHive reported a saved conversation turn and recovery artifact. The reader `opshive_router` used the original memory identities across fresh incidents. The [recorded observations](../benchmarks/recorded_handoffs.json) omit IDs and unrelated candidates.

- **Wrong port.** The reader showed eight passing identity and policy checks, RECALL, zero Gemini calls, zero Gemini tokens, a saved turn and a saved artifact. The lab reconnected after correcting the port.
- **Stopped service.** The decision trace showed the previously successful port memory at 0.9350 similarity and 0.6667 trust. OpsHive rejected it because the ports already matched. It used the service memory at 0.9313 similarity and 0.5000 trust. Service state and application connectivity changed from false to true without a port change. Three additional records lacked trusted verification and were rejected.

These observations come from the displayed UI. The second reader screenshots show the trace and probes only. They do not show its capture receipts or usage counters. No independent portal readback or live model token upload is claimed. The lab uses an allowlisted, model-free repair path. Retrieving context still consumes Meko quota.

The original probe printed only top-level field names and a summary. It missed the nested `results` structure, so all three source counts for that run are unknown. They cannot be recovered from that summary. The updated parser handles [nested source buckets](https://github.com/yugabyte/meko/blob/073f3bb88f9d5321cc33baf302eb79e0045c0c16/src/meko/internal/wire/wire.go), counts conversation hits separately from surrounding thread messages, and accepts legacy flat responses. Tests use synthetic payloads. No additional cloud search was performed to test the change.

The handoff uses `memory_search` independently. Proceed directly to the two-agent check if the probe already ran. The [paired benchmark](../benchmarks/LIVE_EVALUATION.md) and native self-learning commands have offline tests. Neither has been run live for the results above.

Tool and field references come from the [Meko MCP reference](https://docs.mekodata.ai/reference/mcp-server/) and [Meko server source](https://github.com/yugabyte/meko/tree/073f3bb88f9d5321cc33baf302eb79e0045c0c16/src/meko/internal/mcp). The deployment's advertised schemas determine which additional writes can proceed. Unknown required fields or an absent scope stop the call. No unsupported fallback names are tried.

## Optional self-learning checks

These commands use the regular synthetic pack in `MEKO_DATAPACK_ID`. Meko tracks `context_search` for these checks. The two `memory_search` handoffs in the separate demo pack do not establish an improvement here. OpsHive's local trust updates are separate.

- Run `python -m benchmarks.self_learning` to preview the operation offline. No keys are needed.
- With owner or maintainer access, `python -m benchmarks.self_learning --live` discovers schemas and requests status for the last 14 days. Only recognized aggregate counts and action labels are printed. An unrecognized response leaves the counts unknown.
- Only after a relevant change has indexed in the same pack, select a synthetic weak search in Meko. Verify write access and free search quota first. Choose **one** of the commands below and replace its placeholder locally. The first saves a new test prompt and replays it. The second replays an existing prompt. Both consume search quota.

```powershell
python -m benchmarks.self_learning --live --log-id <synthetic-search-log-uuid>
python -m benchmarks.self_learning --live --test-prompt-id <saved-test-prompt-uuid>
```

Each invocation attempts one replay. If a timeout occurs, inspect the latest run in Meko before any retry. OpsHive confirms a new improvement only for `improved` with both `indexing` and `nothing_added_since_last_run` explicitly false. This compares one search. It never authorizes a repair or proves a change in resolution quality. See the [Meko tool reference](https://docs.mekodata.ai/reference/mcp-server/#self-learning-tools).

## Smallest live check

Follow the [setup](../README.md#verify-a-handoff-through-meko) with rotated credentials. The two packs must be separate. Only synthetic data belongs in either pack.

| Action | Expected tool calls, excluding session setup and schema listing |
|---|---|
| Discover | No writes or searches |
| Live probe | One conversation creation, one context search on the regular synthetic pack |
| Save two fixes | One writer conversation, two memory adds to the empty demo pack |
| Verify both faults | Two reader conversations, two memory searches in the demo pack |
| Optional capture for all four successful repairs | Four saved turns, up to four artifacts, no token observations on these model-free paths |

Saved turns may also trigger provider-side extraction. Inspect lifetime quotas before running. The regular replay and incident desk have separate costs. Skip them when proving the handoff. Never run the 20-row dataset loader in the handoff pack.

## Acceptance checklist

- Inspect the discovered schemas locally. Confirm tool availability, explicit datapack scope, and write permission. The probe prints bucket counts and elapsed time. Unrecognized buckets remain unknown.
- Agent A is `opshive_lab_verifier`. A new memory must return one unique ADD identity. Verify the UI shows two confirmed saves. An UPDATE, ambiguous response or interrupted write cannot count as new evidence.
- Agent B is `opshive_router`. Its search query comes from a fresh probe and contains neither a runbook ID nor the expected memory ID. Check both scenarios separately. The trace must identify the same memory, writer, marker, active lifecycle, synthetic source, verified status and expected reference. The policy must independently select it. Both connections must change from failed to working.
- With capture on, check the returned conversation and artifact statuses. Match the displayed run ID to the saved turn and the JSON artifact in Meko. A failed upload does not invalidate a real TCP recovery but cannot be presented as artifact evidence.
- A model-free recovery should produce no usage entries. For a separately authorized Gemini analysis, compare reported counts against the provider response. An incomplete measurement stays incomplete.

## If something fails

- Missing or malformed metadata is never filled from the receipt. A missing writer, mismatched identity, duplicate hit or absent exact match blocks the handoff. Inspect the failing indicators. Do not lower the threshold or replace data from the provider.
- A local receipt in the ignored `benchmarks/live_results/` directory reserves the operation before the first write. If interrupted, reconcile it against the pack before any new attempt. Never blindly delete it or retry an uncertain write.
- If indexing is delayed, wait before a second search. Stop after two attempts. Use **Simulate offline** and the recorded audit if quota or connectivity fails. Label them as offline.
- Keep provider errors, private identifiers and configuration out of the recording. Share only sanitized evidence.

## Knowledge and Postgres review

Use the regular synthetic pack for this optional review. Leave the two saved demo memories untouched. No account checks below are required to run the offline reconstruction. Do not upgrade or provision a paid database.

1. Preview the four reduced observations with `python -m benchmarks.context_review`. This is offline.
2. For direct knowledge verification, open the regular synthetic datapack in Meko Cloud, open **Knowledge Base**, upload [redis-lab.txt](../knowledge/redis-lab.txt) once if absent and wait for indexing. Only use the reviewed synthetic reference. Skip this step if workspace permissions or available free quota are uncertain.
3. For an existing free Postgres endpoint, set `OPSHIVE_AUDIT_DSN` privately in the ignored local environment file. Use the provider's connection settings, a read-only role, the DNS name, `sslmode=verify-full` and its trusted CA for remote connections. For Meko AMP select a database in the regular datapack with an endpoint allowing your address. Never expose a connection string in the recording. See [Meko AMP](https://docs.mekodata.ai/use-meko/amp/) for account-specific setup. No migrations or tables are needed.
4. Choose **one** command. The combined review uses one scoped conversation, one knowledge search, and a read-only database transaction. Each knowledge invocation consumes quota. The SQL-only command does not call Meko tools.

```powershell
python -m benchmarks.context_review --knowledge --postgres
```

With only one source available, use `python -m benchmarks.context_review --postgres` or `python -m benchmarks.context_review --knowledge`. The CLI prints only matching flags and the reduced audit. A match means the exact clause appeared in an identified chunk. It cannot establish document authenticity. No retrieved text becomes an instruction. False means no match among the returned chunks. Null means the knowledge check was omitted. An incompatible result stops the review.

For a learning check after the upload, open **Self-learning** on that same regular pack. Find the original mid-quality synthetic context search about Redis on an incorrect application port. Use its search log ID locally with the [single-replay instructions](#optional-self-learning-checks). A memory ID, a conversation ID or a screenshot run ID cannot substitute for this log. Skip replay if no relevant indexed change, baseline log, write access or free search quota is available. Do not repeat the Redis seed or run the benchmark to prepare this check.

For independent readback, open the **demo** pack, locate the saved reader conversation by its run identifier, then locate the matching OpsHive JSON artifact. Compare the route, candidate references in the trace and before/after connectivity against the saved UI. Keep the identifiers and unrelated account details out of shared material.
