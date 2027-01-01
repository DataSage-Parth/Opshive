# ContextCon entry

**Theme** · Challenge 07 — Best auditability, Show Your Work

**Deadline** · 17 January 2027, 9:30 AM Pacific (PST, UTC−8) / 11:00 PM IST. [Official timeline](https://www.hackerearth.com/lp/challenges/contextcon#timeline)

## Title

OpsHive — Should We Reuse the Last Fix?

## One-liner

OpsHive helps on-call engineers see why an agent rejected its closest memory, which fix it chose and whether the application reconnected.

## Description

A Redis connection fails twice. The fix that worked the first time ranks first again. Would you let an agent repeat it?

In our recorded second incident, the wrong-port fix scored 93.50% similarity and had the stronger track record. But the ports already matched and the service was stopped. OpsHive rejected that memory, used the 93.13% stopped-service match and verified that the application reconnected on the unchanged port.

OpsHive gives the next engineer a decision they can check. The trace shows the writer, similarity, local trust, evidence, rejection reasons and recovery result. Only two reviewed repairs can run in a local Redis-like TCP simulator. Untrusted or quarantined memories cannot authorize a repair.

Reviewers can reconstruct both rankings offline with fresh probes and a new history. They can also download an audit report and rerun twelve synthetic development cases. On that set OpsHive made 12/12 correct recall-or-abstain decisions against 3/12 for a deliberately simple similarity threshold. Four repairs restored connectivity and eight were withheld. These results describe the fixtures only.

## How Meko is used

A verifier agent saves tested fixes in a dedicated Meko datapack. A router agent searches from a new conversation and checks the returned identity and verification metadata against current evidence. The two recorded live searches ranked the port fix first both times. The first reader showed all eight checks passing with zero Gemini calls. OpsHive reported saved conversation turns and recovery artifacts for both writer repairs and the first reader.

An optional retrospective review checks the retrieved knowledge clauses alongside the recorded decisions in PostgreSQL. The query ran on local PostgreSQL with recorded data. The knowledge integration, native self-learning and model usage uploads have mock coverage. Their cloud results and Meko AMP connectivity are unverified. No live cost savings are claimed.

## Reviewer instructions

Follow the [setup guide](https://github.com/DataSage-Parth/Opshive#run-locally). Open **Compare Meko runs** on the overview, choose **View incident** and select **Replay both rankings offline**. Open **Decision audit** to download the report or repeat a synthetic case. This path needs no keys.

- [Code and setup](https://github.com/DataSage-Parth/Opshive)
- [Generated audit](https://github.com/DataSage-Parth/Opshive/blob/main/docs/AUDIT_REPORT.md)
- [Architecture and evidence](https://github.com/DataSage-Parth/Opshive/blob/main/docs/ARCHITECTURE.md)

## Owner checklist outside the form text

Record the [walkthrough](DEMO_SCRIPT.md) and put its viewable URL in the video field. Confirm a signed-out viewer can play the video and access the code. Check that the export is shorter than five minutes and select Challenge 07.
