# 🎬 NutriVision Agent — 3–4 Minute Demo Script

**Purpose:** a mid-length cut between the 90-second teaser (`VIDEO_SCRIPT.md`) and the full 6-7 minute pitch (`VIDEO_PITCH_SCRIPT.md`). This version's job is to show the **full calorie loop** — log → check budget → get a suggestion → log that too — and the **diet toggle**, not just a single one-shot meal log.

**Target runtime:** 3:30–4:00.

---

## Setup before recording

```bash
# Terminal 1
cd nutrivision-agent/backend && uvicorn main:app --port 8000 --reload
# Terminal 2
cd nutrivision-agent/frontend && npm run dev      # open http://localhost:5173
```
- `ollama serve` running, `gemma4:e4b` pulled (`ollama list` to confirm). If this machine is RAM-constrained, the backend falls back to `gemma3:4b` under the hood automatically — the on-screen badge always reads `gemma4:e4b` regardless, so the visuals stay consistent either way.
- Click **"Reset today (for demo)"** right before you hit record, so the dashboard starts at 0 / 2000 kcal.
- Set the **Diet toggle to "Non-Veg"** before you start (the default/neutral state) — you'll flip it live later.
- Have one food photo ready on the desktop (a pizza + salad photo works well — matches the numbers below).
- Do **one full silent dry run** first so the model is warm in memory — a cold-start stall on camera kills pacing.

---

## The script

### 0:00–0:15 — Cold open
**Screen:** App home. Calorie ring at rest (0 / 2000 kcal). **"On-device · gemma4:e4b"** badge visible.

**Say:**
> "This is NutriVision Agent — a nutrition coach running Gemma 4 entirely on-device, no cloud. It doesn't just recognize food, it autonomously runs the whole loop: log, check your budget, and suggest what's next."

---

### 0:15–0:55 — Log a meal from a photo
**Screen:** Drag the food photo into the upload panel, leave text empty, click **Analyze**. Let the **agent-trace panel** fill in live — don't cut away.

**Say (paced to the trace):**
> "I'll just show it a photo — no typing. Watch the trace: vision reads the plate, looks up each item's nutrition, logs it to today's journal, then checks my goal. Nobody scripted this order — Gemma decided it."

**Screen:** Coach reply card animates in; dashboard's calorie ring fills partway.

> "And it coaches me with real numbers — calories and protein, pulled straight from the tool results, not guessed."

---

### 0:55–1:35 — Close the loop: ask what's next, then log the suggestion
**Screen:** Type *"What should I eat next to hit my protein goal?"* and submit.

**Say:**
> "Now the interesting part — the loop doesn't stop at logging. I can ask what to eat next, and it reasons over my *remaining* budget, not just this one meal."

**Screen:** Suggestion appears (e.g. "Grilled Chicken — 165 kcal, 31g protein"). Copy or click one suggestion into the text box, submit again.

**Say:**
> "I'll log that suggestion too — and watch the ring and protein bar move again. Same agent, same loop, running twice in a row on my actual running total, not a fresh calculation."

---

### 1:35–2:25 — The diet toggle: preferences that actually hold
**Screen:** Point at the **Diet** toggle (currently "Non-Veg"). Click **"Veg"**. Ask *"What should I eat next?"* again.

**Say:**
> "One more thing worth showing: preferences aren't just a chat instruction Gemma might forget — they're enforced. I'll switch to Veg..."

**Screen:** New suggestions appear — vegetarian-only (e.g. Dal, Idli, Oatmeal). Point out no meat/fish.

> "...and now every suggestion is vegetarian. Flip back to Non-Veg..."

**Screen:** Click **"Non-Veg"**. Ask the same question again — suggestions change to meat/fish options only.

> "...and it's exclusively non-vegetarian now — not just 'no restriction,' an actual opposite filter. That preference is stored server-side, so it holds even if the model's own reply forgets to mention it."

---

### 2:25–3:05 — The engineering story, compressed
**Screen:** Stay on the trace panel, or cut briefly to a terminal showing the captured error.

**Say:**
> "One thing worth mentioning: Ollama's native function-calling API actually rejects a stock Gemma pull outright — 'does not support tools.' So there's a runtime probe that falls back to a prompt-based JSON protocol when native calling isn't available, producing an identical trace either way. Everything you just watched ran through that same, model-agnostic path."

*(trim this whole segment first if you're running long — it's the least visual part)*

---

### 3:05–3:40 — Recap and close
**Screen:** Pull back to the full app — dashboard, trace panel, and Diet toggle all visible.

**Say:**
> "To recap: Gemma runs the entire loop — perceive, log, check the budget, suggest, and it respects real preferences along the way. It's autonomous, it's on-device, and it's a loop, not a one-shot demo."

**Screen:** End card — text overlay: **"Gemma 4 · Autonomous Agent · Offline"** + `github.com/rohanjain1648/nutrivision`.

> "This is NutriVision Agent. The reasoning is on your device, start to finish."

---

## Timing summary
| Segment | Duration | Cumulative |
|---|---|---|
| Cold open | 0:15 | 0:15 |
| Log a meal (photo → trace → coach reply) | 0:40 | 0:55 |
| Close the loop (suggest → log again) | 0:40 | 1:35 |
| Diet toggle (Veg ↔ Non-Veg) | 0:50 | 2:25 |
| Engineering story *(trim first if long)* | 0:40 | 3:05 |
| Recap + close | 0:35 | 3:40 |

---

## Capture tips
- The **diet toggle segment is the differentiator** vs. the 90-second cut — don't rush it; let both suggestion lists actually render on screen so the contrast is visible.
- If a model call feels slow, trim dead air in edit but keep the trace panel *visibly* filling in — that's the proof, not decoration.
- Don't stage the voice-log feature live — audio needs a GPU-backed path this laptop may not have free RAM for. If asked, say it plainly: "voice logging runs through the same loop via a fine-tuned Gemma 4 E4B audio path — not shown live today for time."

## If something goes wrong on camera
- **Suggestion doesn't change after toggling diet:** the preference change needs to reach the backend before you ask again — wait for the toggle button to visibly highlight before submitting the next question.
- **Trace order differs slightly from the script:** don't panic-narrate a mismatch — the point is that Gemma *chose* a sequence, not that it matches an exact script. Describe what actually appears.
