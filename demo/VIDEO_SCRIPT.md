# 🎬 NutriVision Agent — 90-Second Demo Video Script

**Goal:** prove it works, show Gemma reasoning live, land the "offline" wow. Judges skim — front-load the payoff.

**Format:** 1080p screen recording (OBS / Loom / Windows Game Bar `Win+G`). Optional voiceover; on-screen captions if silent. Keep it **under 90s**.

**Setup before recording**
```bash
# Terminal 1
cd nutrivision-agent/backend && uvicorn main:app --port 8000 --reload
# Terminal 2
cd nutrivision-agent/frontend && npm run dev      # open http://localhost:5173
```
Have one food photo ready on the desktop. Do a practice run so the agent response is warm (faster).
Click **"Reset today (for demo)"** right before you hit record, so the dashboard starts at 0.

---

## Shot list

| # | Time | On screen | Voiceover / caption |
|---|------|-----------|---------------------|
| 1 | 0:00–0:08 | App home: calorie ring at rest, **"On-device · gemma4:e4b"** badge in corner. Cursor points at the badge. | "This is NutriVision Agent — a nutrition coach running Gemma 4 **entirely on my laptop**. No cloud." |
| 2 | 0:08–0:14 | **Turn off Wi-Fi** (toggle in the OS tray, on camera). App still fully responsive. | "Watch — I'll turn off Wi-Fi. It doesn't care. Everything is on-device." |
| 3 | 0:14–0:24 | Drag a food photo into the upload panel; type nothing; click **Analyze**. | "I just show it my plate — a photo, or one sentence." |
| 4 | 0:24–0:45 | **The agent-trace panel fills in live**, step by step: 👁️ vision → 🔎 lookup → 📓 log → 📊 summary → 🎯 goal → 🍽️ suggest. Slow-zoom on the panel. | "Nobody scripted this. **Gemma decides each step** — identify the food, look it up, log it, check my goal, suggest what's next." |
| 5 | 0:45–0:58 | The **Coach reply** card animates in; highlight the numbers. Cursor traces "722 kcal / 1278 left". | "And it coaches me — with real numbers, grounded in tools, not hallucinated." |
| 6 | 0:58–1:10 | The **daily dashboard** updates: the calorie ring fills in, the protein bar and macro cards update. | "The dashboard updates instantly — protein, carbs, fat, calories remaining." |
| 7 | 1:10–1:22 | Quick cut: tap the **Veg** toggle, then type *"What should I eat next to hit my protein goal?"* → agent replies with veg-only suggestions. | "Ask it anything — it reasons over your whole day, and respects preferences like diet." |
| 8 | 1:22–1:30 | End card: logo + text **"Gemma 4 · Autonomous · 100% Offline"** + `github.com/rohanjain1648/nutrivision`. | "NutriVision Agent. The intelligence is on your device. The data never leaves it." |

---

## Capture tips
- **Record the Wi-Fi toggle on-screen** (shot 2) — it's the single most convincing moment; don't cut away from it.
- If a live model call feels slow, it's fine to trim dead air in edit — but keep the trace panel filling in *visible*, that's the star.
- Grab the same moments as **stills** for the 5 screenshot placeholders in `BLOG.md` while you're here.
- Export MP4, upload to YouTube (unlisted is fine) or attach the file directly in the Kaggle Writeup "Attachments" section.

## Fallback (no GPU / short on time)
Record the **Kaggle notebook** (`nutrivision_agent_demo.ipynb`) running top-to-bottom instead — the capability probe + the 7-call trace printing live is itself a compelling, legitimate demo and needs no frontend.
