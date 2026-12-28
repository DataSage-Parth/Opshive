# ContextCon submission

## Title

OpsHive — Should We Reuse the Last Fix?

## Theme

Challenge 07 · Best auditability · Show Your Work

## One-liner

OpsHive shows on-call engineers which past fix an agent trusted, why it rejected another, and whether the repair actually worked.

## Description

The fix that worked last time is the top match again. Should an agent repeat it?

In two lab incidents with live Meko retrieval, the port fix ranked first both times. On the second incident it had earned more trust, too. But the ports already matched and the service was down. OpsHive rejected the port fix, selected the lower-ranked service runbook and restored connectivity on the unchanged port.

OpsHive lets an engineer follow the decision from a retrieved memory to a fresh connectivity check. The trace shows who wrote each memory, its repair history, and the evidence that supported or contradicted it. A quarantined memory cannot authorize a repair. Only two reviewed runbooks can change the local simulator. Text entered at the incident desk receives advisory analysis.

Judges can inspect twelve recorded decisions, rerun a case against fresh local TCP sockets and download an audit report. In our synthetic development set, OpsHive made 12 of 12 correct recall-or-abstain decisions, compared with 3 of 12 for a deliberately simple similarity threshold. Four repairs restored connectivity and eight were withheld. These results measure the local policy on those fixtures only.

## How Meko is used

Meko is the shared context layer for live investigations. A verifier agent can save a lab-tested fix in a dedicated datapack. A separate router agent searches from a new conversation. Before reuse, OpsHive checks the returned memory ID, writer, original verification metadata, local trust policy and current evidence.

Optional native capture links a decision summary to a conversation and stores sanitized recovery evidence as a JSON artifact. When Gemini reports complete usage, OpsHive can attach the measured counts to the saved turn. The separate context search probe checks source availability. The submitted offline audit uses synthetic memories. In our live handoff, the writer saved both verified fixes with conversation turns and recovery artifacts. The router retrieved them in separate investigations. The first recovery showed all eight checks passing and zero Gemini calls. Both recoveries ran inside the local TCP simulator.

## Links to complete before submission

- [Repository](https://github.com/DataSage-Parth/Opshive)
- [Audit report](AUDIT_REPORT.md)
- [Setup and architecture](../README.md)
- Add the public video URL after checking playback in a signed-out browser.
- [Recorded Meko handoffs](../benchmarks/recorded_handoffs.json)
