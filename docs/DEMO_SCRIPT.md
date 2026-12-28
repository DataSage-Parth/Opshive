# OpsHive · 4:30 demo

**Before recording** — Start one local worker. Open Overview, the audit report and the Meko portal in separate tabs. Hide browser account details, API keys and terminals. Record a real save and both reader checks during your first successful live run to conserve quota. If using that footage later, label it “Recorded Meko run”. Never resave the fixtures for a retake.

## 0:00–0:25 · The incident

**Show** the Overview. Click **Explain a decision**.

**Say** “An app can’t connect to Redis. The closest past incident says restart the service. Before anyone acts, the on-call engineer has two questions. Was Redis actually down? And which piece of evidence made the agent choose a fix? OpsHive puts both answers in one place.”

## 0:25–1:05 · Challenge the obvious answer

**Show** case 01 in Decision audit. Scroll to the two memory rows and pause. Keep both similarities visible.

**Say** “This first case is a recorded synthetic exercise. That 0.99 match says Redis stopped. But the service answered a ping. Restarting it would leave the app pointing at the wrong port. The 0.60 match explains that mismatch. Each row names its writer and its local trust score. Both start at 0.5 because neither has a previous outcome here. The probe breaks the tie.”

## 1:05–1:40 · Verify recovery

**Show** **Rerun in the offline arena**. Scroll to the before and after probes. Highlight the two port numbers, then the connection result.

**Say** “This is a fresh local TCP simulator. The app fails to connect, even though the service responds. The router checks the stored reference against an approved runbook. The lab checks the evidence again, corrects only its own port setting and pings through the app’s endpoint. The connection works. No model-generated commands run.”

## 1:40–2:10 · Show a refusal

**Show** **Quarantined memory** in the arena. Click **Execute challenge**. Point to the trust score, exclusion and disconnected result.

**Say** “Here the memory looks relevant but has two recorded failures. It is quarantined. The agent asks for investigation and leaves the lab unchanged. A correct refusal is one of the outcomes we test.”

## 2:10–3:15 · Pass the fix between agents

**Show** the Replay laboratory. Play the recorded real Meko handoff, or use **Save two verified fixes to Meko** once on a fresh demo pack. Choose **Incorrect application port** and **Verify handoff via Meko**. Show the run ID, returned writer, eight checks and recovery. Cut to **Stopped service** and the second result. Trim waits and mark any time cuts.

**Say only if verified** “Agent A verifies both approved repairs and saves their IDs in Meko. Agent B starts a separate conversation and searches using symptoms from fresh probes. Look at the writer and memory identity. The original marker and verified status survived the trip, and the local policy independently selected this record. Only then could the second agent reuse the fix. The reader made zero Gemini calls. Meko retrieval still used quota.”

**If either check fails**, show the failed indicator. Explain why the repair was withheld. Do not describe that case as a successful transfer.

## 3:15–3:55 · Follow the decision

**Show** one actual confirmed Meko turn and JSON artifact, linked by run ID. Then open **Decision audit → Download audit report** and scroll to case 01. Keep credentials and unrelated data outside the frame.

**Say if saved** “Here is the saved turn. It contains the candidate IDs, reasons, route and outcome. This report ties that run to its before and after checks without including ports or raw logs.”

**Always say** “The downloaded report covers a separate set of twelve offline decisions. A reviewer can pick any case and rerun the same fixture.”

## 3:55–4:30 · Results and limits

**Show** the Overview comparison, then the results table in the README.

**Say** “We built twelve synthetic development cases. A deliberately simple policy that takes the closest match above a threshold got three decisions right. OpsHive got twelve right, verified four recoveries and withheld eight repairs. We tested when to reuse a fix on this set. Production reliability and live cost savings remain open questions. When an engineer asks why the agent acted, they can check the memory, the evidence and the result.”

## Provider outage fallback

Keep the same timings. Use labeled footage from a previously verified run if available. Otherwise at 2:10 choose **Simulate offline** for each fault. Keep the simulation label on screen. Say “The provider is unavailable. This demonstrates the handoff checks using fixture memory and real local probes. Cloud retrieval remains unverified.” At 3:15 show the candidate trace and downloaded offline audit only. Omit all claims about actual cloud saves or measured cost. End at 4:30 and verify the exported duration is strictly under five minutes.
