# OpsHive · 4:30 recording plan

Record the browser content at 1080p. Target 4:20 of footage, with ten seconds for transitions. Cut at 4:30. The time ranges include the clicks and pauses. Never show the environment file, terminal paths, browser tabs, personal data, credentials or unredacted IDs. No live provider requests are needed.

## Before recording

From the repo root in PowerShell, using your existing activated Python 3.13 environment, run these commands. For a fresh machine follow the [setup guide](../README.md#run-locally) first.

```powershell
python -m pip install -r requirements-lock.txt
python -m pip check
python -m pytest tests -q
python -m uvicorn webapp:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/ and click **Compare Meko runs**. In another tab open [the report](AUDIT_REPORT.md) in a Markdown viewer. Prepare cropped images of the original writer confirmation, first reader checks and second reader trace. Label them “Recorded Meko retrieval · 28 December 2026 · local TCP lab”. Leave the seed, live replay and handoff controls alone. Keep the two percentages visible together at the start.

## 0:00–0:25 · The decision

**Screen** — Overview → Compare Meko runs. Zoom into the second card, **Stopped service**. Point first to the red row, then to the green one.

**Say** — “An application can’t connect to Redis. Our agent finds a past fix with 93.50% similarity. It rejects that fix and uses the 93.13% match instead. The lower-ranked fix works. If you were on call, what evidence would you want before trusting that decision?”

## 0:25–0:55 · Where the memory came from

**Screen** — Show the cropped writer confirmation and first reader checks. On the first card, choose **View incident**. Open **About these runs** in the diagram, then close it.

**Say** — “These two incidents ran in a controlled TCP simulator with live Meko retrieval. A verifier agent tested two fixes and saved them in a dedicated datapack. A second agent searched from a fresh conversation. In the first incident the service responded, but the app was trying the wrong port. The reader checked the returned memory and corrected the port. It reconnected with zero Gemini calls.”

## 0:55–1:30 · The contradiction

**Screen** — Select **02 Stopped service**. Show the second reader trace. Point to 0.6667 versus 0.5000 trust. Show the before and after probes with matching ports.

**Say** — “In the next incident the port fix led on both similarity and trust. It had just worked. But look at the ports. They already match. And the service is stopped. Changing the port would leave it stopped. The router rejected that memory, selected the start-service runbook and checked connectivity again. The port stayed exactly the same. The app went from disconnected to connected. That is why the second choice won.”

## 1:30–2:15 · Test the explanation

**Screen** — Overview → **Replay both rankings offline**. Leave **2 / Stopped service** selected. Show the checks, fresh probes and decision trace. Switch the dropdown to **1 / Incorrect application port**.

**Say** — “Now I’ll repeat the decision offline. We keep the two candidate scores from each recording. We rebuild the fixtures and start with an empty local history. The app measures both faults again using fresh sockets. The first repair earns trust for the port memory. The second probe still rules it out. The recorded verdict isn’t an input. I can switch between the two incidents to inspect which memory passed, which one failed and what the service actually did. Only two reviewed repairs can run inside this simulator.”

## 2:15–2:55 · Show a refusal

**Screen** — Decision audit → Recorded case → **03 · Quarantined memory** → **Rerun in the offline arena**. Pause on the route and rejection reason.

**Say** — “What if the right-looking memory has failed repeatedly? This is a separate synthetic exercise. Two consecutive failures have put the memory in quarantine. Even a close match can’t authorize that repair. OpsHive routes the incident to investigation. The app stays disconnected, and the trace tells the engineer why. We count a justified refusal as a correct decision. No model-generated command runs.”

## 2:55–3:35 · Follow the evidence

**Screen** — Show the cropped saved-turn and artifact statuses. If independently checked, show the matching redacted portal entries. Return to Decision audit → **Download audit report**. Open AUDIT_REPORT.md and show its first two tables.

**Say** — “The writer reported a saved conversation and recovery artifact for each fix. The first reader also reported both saves. The conversation summary links the decision to the candidate memories. The artifact records the before and after checks without raw prompts or port numbers. The downloadable audit starts with the two recorded handoffs, then separates out the synthetic cases. A reviewer can inspect the evidence without using our credentials.”

## 3:35–4:05 · Compare decisions

**Screen** — Overview → scroll below the handoff panel to the offline results. Show the README comparison table.

**Say** — “On twelve synthetic development cases, a deliberately simple similarity threshold got three decisions right. OpsHive got twelve right, verified four recoveries and withheld eight repairs. The baseline only made decisions. It couldn’t execute repairs. This is a test of our policy on these fixtures. It doesn’t measure production reliability or total token savings.”

## 4:05–4:30 · Close

**Screen** — Return to **Compare Meko runs**. Hold the second card on screen. End with OpsHive and the repository URL.

**Say** — “The most useful thing this agent remembered was a fix it had to reject. With OpsHive, the engineer can see who supplied the memory, which observation contradicted it, and whether the alternative worked. That’s what I want from a decision trace when the next alert arrives.”

## Fallback

If the portal is unavailable, use the cropped confirmation and the report. If the original captures are unavailable, use the two Overview cards labeled as transcriptions and omit the portal close-up. If local sockets fail, show the recorded report and explicitly say the rerun is unavailable. Never present a reconstruction as a new cloud run.
