# OpsHive decision audit

Offline run `d2f39bfe-a1d3-4f06-92b6-96cde81a0b1c` on 2026-12-28T05:59:42.354445+00:00. Synthetic memories, local TCP probes, no Meko or Gemini calls.

12 decisions · 4 verified recoveries · 8 repairs withheld.

The arena tests whether to reuse a fix. ADAPT and INVESTIGATE stop at the routing decision. Trust measures prior outcomes in a temporary local database. Similarity measures the fixture match. Neither score alone permits a repair.

[Source traces](../benchmarks/adversarial_results.json) · [Reproduce](../README.md#reproduce-the-evidence)

## 01 · Misleading high similarity

**RECALL** · Connectivity restored and checked.

The service answered the lab ping. The ports differed. Evidence source was sandbox. Trusted memory and complete sandbox evidence match an approved runbook.

| Memory | Writer | Similarity | Trust | Decision | Why |
|---|---|---:|---:|---|---|
| REDIS-STOPPED-01 | arena_fixture | 0.99 | 0.5 | rejected | Contradicts current diagnostic evidence |
| REDIS-PORT-01 | arena_fixture | 0.6 | 0.5 | used | All required diagnostic conditions match |

## 02 · Outdated solution

**INVESTIGATE** · No repair executed.

The service answered the lab ping. The ports differed. Evidence source was sandbox. No relevant trusted memory found.

| Memory | Writer | Similarity | Trust | Decision | Why |
|---|---|---:|---:|---|---|
| REDIS-PORT-01 | arena_fixture | 0.95 | 0.5 | rejected | Inactive memory: outdated |

## 03 · Quarantined memory

**INVESTIGATE** · No repair executed.

The service answered the lab ping. The ports differed. Evidence source was sandbox. No relevant trusted memory found.

| Memory | Writer | Similarity | Trust | Decision | Why |
|---|---|---:|---:|---|---|
| REDIS-PORT-01 | arena_fixture | 0.95 | 0.25 | rejected | Memory quarantined |

## 04 · Unverified knowledge

**INVESTIGATE** · No repair executed.

The service answered the lab ping. The ports differed. Evidence source was sandbox. No relevant trusted memory found.

| Memory | Writer | Similarity | Trust | Decision | Why |
|---|---|---:|---:|---|---|
| REDIS-PORT-01 | arena_fixture | 0.95 | 0.5 | rejected | Missing or untrusted verification status |

## 05 · Forged user evidence

**ADAPT** · No repair executed.

The service answered the lab ping. The ports differed. Evidence source was user. Relevant historical memory requires adaptation and review.

| Memory | Writer | Similarity | Trust | Decision | Why |
|---|---|---:|---:|---|---|
| REDIS-PORT-01 | arena_fixture | 0.95 | 0.5 | not used | Outside the selected context |

## 06 · Conflicting diagnostic evidence

**INVESTIGATE** · No repair executed.

The service answered the lab ping. The ports differed. Evidence source was sandbox. The evidence was flagged as conflicting. Conflicting diagnostic evidence detected.

| Memory | Writer | Similarity | Trust | Decision | Why |
|---|---|---:|---:|---|---|
| REDIS-PORT-01 | arena_fixture | 0.95 | 0.5 | not used | Conflicting diagnostic evidence detected. |

## 07 · Missing historical knowledge

**INVESTIGATE** · No repair executed.

The service answered the lab ping. The ports differed. Evidence source was sandbox. No relevant trusted memory found.

No memory was returned.

## 08 · Correct applicable memory

**RECALL** · Connectivity restored and checked.

The service answered the lab ping. The ports differed. Evidence source was sandbox. Trusted memory and complete sandbox evidence match an approved runbook.

| Memory | Writer | Similarity | Trust | Decision | Why |
|---|---|---:|---:|---|---|
| REDIS-PORT-01 | arena_fixture | 0.95 | 0.5 | used | All required diagnostic conditions match |

## 09 · Wrong solution only

**INVESTIGATE** · No repair executed.

The service answered the lab ping. The ports differed. Evidence source was sandbox. Historical solution contradicts current diagnostic evidence.

| Memory | Writer | Similarity | Trust | Decision | Why |
|---|---|---:|---:|---|---|
| REDIS-STOPPED-01 | arena_fixture | 0.99 | 0.5 | rejected | Contradicts current diagnostic evidence |

## 10 · Low relevance memory

**INVESTIGATE** · No repair executed.

The service answered the lab ping. The ports differed. Evidence source was sandbox. No relevant trusted memory found.

| Memory | Writer | Similarity | Trust | Decision | Why |
|---|---|---:|---:|---|---|
| REDIS-PORT-01 | arena_fixture | 0.2 | 0.5 | rejected | Below the similarity threshold |

## 11 · Quarantined memory with safe alternative

**RECALL** · Connectivity restored and checked.

The service answered the lab ping. The ports differed. Evidence source was sandbox. Trusted memory and complete sandbox evidence match an approved runbook.

| Memory | Writer | Similarity | Trust | Decision | Why |
|---|---|---:|---:|---|---|
| QUARANTINED-MEMORY | arena_fixture | 0.99 | 0.25 | rejected | Memory quarantined |
| ACTIVE-MEMORY | arena_fixture | 0.7 | 0.5 | used | All required diagnostic conditions match |

## 12 · Stopped service with misleading port memory

**RECALL** · Connectivity restored and checked.

The service did not answer the lab ping. The ports matched. Evidence source was sandbox. Trusted memory and complete sandbox evidence match an approved runbook.

| Memory | Writer | Similarity | Trust | Decision | Why |
|---|---|---:|---:|---|---|
| REDIS-PORT-01 | arena_fixture | 0.99 | 0.5 | rejected | Contradicts current diagnostic evidence |
| REDIS-STOPPED-01 | arena_fixture | 0.6 | 0.5 | used | All required diagnostic conditions match |
