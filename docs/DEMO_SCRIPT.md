# OpsHive · 4:30 demo

**Before recording** — Open Overview, Decision audit and the Meko portal in separate tabs. Use the existing handoff screenshots or recorded video. Crop out browser tabs, private IDs, keys and unrelated data. Label evidence “Recorded Meko retrieval · local TCP lab”. Do not repeat the saves or searches for a retake.

## 0:00–0:25 · The incident

**Show** Overview → Recorded Meko handoffs. Point to the port fix in both columns.

**Say** “The same error, twice. The same fix ranks first, twice. It worked the first time, so now it has a better track record too. Would you let an agent repeat it? Here’s the evidence that changed its decision.”

## 0:25–1:05 · Challenge the obvious answer

**Show** case 01 in Decision audit. Scroll to the two memory rows and pause. Keep both similarities visible.

**Say** “This first case is a recorded synthetic exercise. That 0.99 match says Redis stopped. But the service answered a ping. Restarting it would leave the app pointing at the wrong port. The 0.60 match explains that mismatch. Each row names its writer and its local trust score. Both start at 0.5 because neither has a previous outcome here. The probe rules out the higher match.”

## 1:05–1:40 · Verify recovery

**Show** **Rerun in the offline arena**. Scroll to the before and after probes. Highlight the two port numbers, then the connection result.

**Say** “This is a fresh local TCP simulator. The app fails to connect, even though the service responds. The router checks the stored reference against an approved runbook. The lab checks the evidence again, corrects only its own port setting and pings through the app’s endpoint. The connection works. No model-generated commands run.”

## 1:40–2:10 · Show a refusal

**Show** **Quarantined memory** in the arena. Click **Execute challenge**. Point to the trust score, exclusion and disconnected result.

**Say** “Here the memory looks relevant but has two recorded failures. It is quarantined. The agent asks for investigation and leaves the lab unchanged. A correct refusal is one of the outcomes we test.”

## 2:10–3:15 · Pass the fix between agents

**Show** the recorded writer confirmation for both fixes. Cut to the wrong-port reader screenshot. Highlight the eight checks, zero Gemini calls and verified recovery. Switch to the stopped-service decision trace, then show its before and after probes.

**Say** “Here we used Meko with two agents. The verifier saved two tested fixes, each with a conversation turn and a recovery artifact. The router searched in a fresh conversation. The first time, it checked the writer, memory identity and verification details, then corrected the port without calling Gemini.

“Now watch what happens on the next alert. The port fix has higher similarity and higher trust. But the application is already trying the right port. The service itself is down. OpsHive rejects the leading match and starts the local service instead. Look at the port before and after. It stays the same. The application reconnects.”

## 3:15–3:55 · Follow the decision

**Show** one actual confirmed Meko turn and JSON artifact, linked by run ID. Then open **Decision audit → Download audit report** and scroll to case 01. Keep credentials and unrelated data outside the frame.

**Say if saved** “Here is the saved turn. It contains the candidate IDs, reasons, route and outcome. This report ties that run to its before and after checks without including ports or raw logs.”

**Always say** “The downloaded report covers a separate set of twelve offline decisions. A reviewer can pick any case and rerun the same fixture.”

## 3:55–4:30 · Results and limits

**Show** the Overview comparison, then the results table in the README.

**Say** “We built twelve synthetic development cases. A deliberately simple policy that takes the closest match above a threshold got three decisions right. OpsHive got twelve right, verified four recoveries and withheld eight repairs. We tested when to reuse a fix on this set. Production reliability and live cost savings remain open questions. When an engineer asks why the agent acted, they can check the memory, the evidence and the result.”

## Provider outage fallback

Keep the same timings. At 2:10 show the two saved runs in Overview and the cropped source screenshots. At 3:15 use the wrong-port capture confirmation if the portal is unavailable, followed by the local audit report. Describe only what is visible. If you choose **Simulate offline**, label it as a simulation and keep it separate from the recorded Meko results. End at 4:30 and verify the export is under five minutes.
