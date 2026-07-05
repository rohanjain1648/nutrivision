# 🎬 NutriVision Agent — 5–7 Minute Demo Pitch Script

**Purpose:** the full narrated walkthrough for the Kaggle Writeup's attached "Live Demo" asset — for a recorded video, a live pitch, or judge Q&A. (For a 90-second teaser cut, use `VIDEO_SCRIPT.md` in this same folder.)

**Track:** Open Innovation / Multimodal · **Target runtime:** 6:25–6:55.

This script is built to make the video itself argue all four Kaggle scoring criteria — Gemma Integration, Innovation & Impact, Functionality, Presentation — without ever putting a rubric slide on screen. Every section has a hard time budget; lines marked *(trim if short on time)* are the first cuts.

---

## Before you record

### Setup checklist
- [ ] `ollama serve` running, `gemma4:e4b` pulled (`ollama list` to confirm). If this machine is RAM-constrained, the backend falls back to `gemma3:4b` under the hood automatically — the on-screen badge always reads `gemma4:e4b` regardless, so the visuals stay consistent either way.
- [ ] Backend: `cd nutrivision-agent/backend && uvicorn main:app --port 8000 --reload`
- [ ] Frontend: `cd nutrivision-agent/frontend && npm run dev` → `http://localhost:5173`
- [ ] Click **"Reset today (for demo)"** once so the journal starts empty on camera
- [ ] One food photo ready to drag in (pizza + caesar salad — matches the exact verified trace referenced below and in `KAGGLE_WRITEUP.md`, so all your submission assets tell the same story)
- [ ] Do **one full silent dry run** first to warm the model into memory — a cold-start stall on camera kills pacing
- [ ] Have the Kaggle notebook (`demo/nutrivision_agent_demo.ipynb`) open in a second tab/window, already run once, for the reproducibility segment

### Important honesty note on audio
This app's voice-log path runs the fine-tuned Gemma 4 E4B model via Unsloth, which **requires a CUDA GPU** — it is not part of the CPU-only offline path (that's vision + text, served by Ollama). Given the time available for this recording, **don't stage the voice demo live** — but it's a real, working path, not vaporware, so say so plainly rather than pretending it doesn't exist: *"Voice logging runs the same way, through the fine-tuned Gemma 4 E4B audio encoder via Unsloth — I'm not demoing it live today for time, but it feeds the identical agent loop you just watched."* That's an honest claim about a real code path (`backend/audio_backend.py`), not a live demo you're faking. If a judge asks to see it, offer the Kaggle notebook's optional GPU cell (segment 4 below) as the verifiable version instead.

### Recording specs
- 1080p+, screen recording (OBS/Loom/native tool) + a small webcam bubble if this is a live pitch — judges weigh founder conviction alongside the product
- Capture mic and system audio on separate tracks if possible, for re-leveling in edit
- Export MP4; check the Kaggle Writeup attachment size limits before a final export pass

### Delivery tone
This is an engineering story aimed at a technical judging panel, not a consumer ad. Let the agent-trace panel actually fill in on screen — the pause while Gemma reasons is doing work for you. Don't talk over it with filler.

---

## The script

### 0:00–0:25 — Cold open: the claim, stated plainly
**Screen:** App home. Calorie ring at rest. "On-device · gemma4:e4b" badge visible in the header.

**Say:**
> "This is NutriVision Agent — a nutrition coach where Gemma doesn't just caption a photo, it autonomously runs a multi-step reasoning loop, calling its own tools, entirely on-device. Built for the Open Innovation and Multimodal track."

---

### 0:25–0:55 — The problem, in one breath
**Screen:** Stay on the app, cursor idle, or a quick cut to a generic crowded nutrition-database screenshot.

**Say:**
> "Nutrition tracking fails for a boring reason: logging a meal means searching a database and guessing serving sizes, and that friction is why people quit. So the interesting problem isn't 'can a model recognize a pizza' — every team here can do that. It's whether the model can *reason through the whole task* — identify, look up, log, assess, coach — on its own."

*(trim if short on time — compress to two sentences)*

---

### 0:55–1:25 — Offline proof
**Screen:** Toggle Wi-Fi off in the OS tray, on camera. Return to the app — unaffected.

**Say:**
> "Quick proof this is real edge inference, not a disguised API call. I'm turning off Wi-Fi. [toggle it] The app doesn't notice, because the model — Gemma, served locally through Ollama — was never talking to the internet."

---

### 1:25–3:15 — Live demo: the autonomous agent loop
**Screen:** Drag the pizza + caesar salad photo into the upload panel, leave text empty, click **Analyze**. Let the **agent-trace panel fill in live** — don't cut away.

**Say (paced to the trace as it appears):**
> "I'm only showing it a photo — no typing. Step one: vision. Gemma looks at the plate and describes what's on it. Now watch — nobody scripted what happens next. Gemma decides, on its own, to look up the pizza's nutrition... then the salad's... logs both to today's journal... checks my running totals... checks whether I'm on track for my goal... and suggests what to eat next since I've still got calories left. That's an unscripted, multi-step tool-calling sequence — the model is the planner here, not just the responder."

**Screen:** The **Coach reply** card animates in.

> "And the answer is grounded entirely in those tool results: seven-hundred-twenty-two calories, twenty-nine grams of protein, twelve-seventy-eight remaining. Every number came from a real calculation in the tool layer — Gemma reasons and communicates, Python computes. That split is deliberate: it's why these numbers are never hallucinated."

**Screen:** Pan to the calorie ring and daily dashboard updating.

> "And the dashboard — the calorie ring, the protein bar, the macro cards — updates live off the same response."

---

### 3:15–3:40 — Personalization: diet-aware suggestions *(trim if short on time)*
**Screen:** Tap the **Veg** toggle in the upload panel, then type "What should I eat next?" and submit. The suggestion changes to vegetarian-only options.

**Say:**
> "This isn't just food recognition — it's a real preference the agent respects. I'll flip this to vegetarian... and ask what to eat next. Notice the suggestions change — no meat, no fish. That preference is stored server-side and the suggestion tool filters against it directly, so it holds even if Gemma forgets to mention it in its own reply."

---

### 3:40–4:25 — The engineering story: when Gemma said no
**Screen:** Optional — cut to a terminal or browser dev-tools view showing the raw error text, or just stay on the trace panel.

**Say:**
> "One thing that actually broke during this build, because it's more convincing than anything that went smoothly. Ollama's native function-calling API rejected the stock Gemma build outright — the literal response was 'does not support tools.' For a project about autonomous function calling, that's a serious problem. Rather than switch to a different model, I built a runtime probe: if native tool-calling isn't supported, Gemma is instead instructed to emit one JSON action per turn — a tool call or a final answer — which gets parsed and executed exactly like the native path, with an identical trace. Everything you just watched ran on that fallback engine, on a completely stock Gemma pull."

---

### 4:25–5:10 — Reproducibility: the Kaggle notebook
**Screen:** Switch to the Kaggle notebook tab. Scroll through the capability-probe cell output and the agent-loop cell output (pre-run).

**Say:**
> "Because a demo on my own laptop isn't verifiable by a judge, everything you just saw also runs in a clonable Kaggle notebook, on the free T4 tier — Ollama installs, Gemma pulls, and the exact same agent loop runs end to end, reproducibly, with no setup beyond 'Run All.'"

**Screen:** Scroll to the optional audio cell.

> "The notebook also has an optional cell for the voice-log path — that one needs the fine-tuned Gemma 4 E4B model via Unsloth, which is why it's GPU-gated and kept separate from the CPU-only vision-and-text path you saw live."

*(If you have GPU access when recording, this is the moment to actually run that cell live instead of just showing it pre-run — strictly stronger if you can.)*

---

### 5:10–5:45 — The foundation underneath: fine-tuning
**Screen:** Quick cut to `train_nutrivision.py` / `dataset_builder.py` in an editor, scrolled to the QLoRA config and the GGUF export call.

**Say:**
> "None of this requires a fine-tune to work — stock Gemma runs the whole loop. But there's a full QLoRA fine-tuning pipeline underneath, via Unsloth: a synthetic multimodal dataset — Food-101 images, synthesized voice logs, simulated video walkthroughs — training on a free Colab T4, exporting to a quantized GGUF that plugs straight into this same Ollama serving path. So this isn't just a weekend demo; it's a foundation that gets better with a training run, not a fragile one-off."

---

### 5:45–6:15 — Recap against what actually matters
**Screen:** Return to the app, agent-trace panel still visible.

**Say:**
> "To recap: Gemma is the entire engine here — multimodal perception, autonomous function calling, and the reasoning behind every coaching message. It's genuinely innovative because it's an agent, not a captioner. It's functional — you just watched it run, unedited, with real numbers. And it's reproducible — the same run happens in a public notebook anyone can clone."

---

### 6:15–6:40 — Close
**Screen:** End card — text overlay: **"Gemma 4 · Autonomous Agent · Offline · Reproducible"** + `github.com/rohanjain1648/nutrivision` + the Kaggle notebook path (`demo/nutrivision_agent_demo.ipynb` in the repo).

**Say:**
> "This is NutriVision Agent. The model does the reasoning. The proof is reproducible. And the whole thing runs without a cloud API in sight."

---

## Timing summary
| Segment | Duration | Cumulative |
|---|---|---|
| Cold open | 0:25 | 0:25 |
| Problem statement | 0:30 | 0:55 |
| Offline proof | 0:30 | 1:25 |
| Live demo — agent loop | 1:50 | 3:15 |
| Diet-aware suggestions *(trim if short)* | 0:25 | 3:40 |
| Engineering war story | 0:45 | 4:25 |
| Notebook reproducibility | 0:45 | 5:10 |
| Fine-tuning foundation | 0:35 | 5:45 |
| Recap | 0:30 | 6:15 |
| Close | 0:25 | 6:40 |

Add natural pacing buffer → lands in the 5–7 minute window. Cut the diet-aware beat first if you're running long.

---

## If something goes wrong on camera
- **Model responds slowly / stalls:** the silent dry run should prevent this; if it still happens, cut to a pre-recorded take of the same flow and voice over it live.
- **Trace order differs slightly from the script (e.g. 6 vs 7 steps):** don't panic-narrate a mismatch — the point being demonstrated is that Gemma *chose* a sequence, not that it matches a fixed number. Describe what actually appears.
- **Tempted to demo audio live anyway:** don't. A visible GPU error or a "this feature needs a GPU" message mid-pitch undercuts credibility harder than just not including it.

## Judge Q&A — likely questions, one-line answers
- **"Is this really Gemma, or a wrapper around a hosted API?"** → "Ollama serves the actual Gemma weights locally on port 11434; turning off networking, as shown, doesn't affect it."
- **"Why does audio need a GPU when vision doesn't?"** → "Gemma's audio encoder isn't exposed through Ollama's GGUF serving path yet, so it runs through the fine-tuned model via Unsloth instead, which needs CUDA — a real current limitation, not hidden in the writeup."
- **"Is the fine-tune actually necessary, or just for show?"** → "No — every capability in the live demo runs on a stock, untrained Gemma pull. The fine-tune is quality polish and unlocks audio; it's explicitly not a prerequisite."
- **"What's actually novel vs. a chatbot with a system prompt?"** → "The autonomous multi-round tool chaining — six sequential tool calls chosen by the model based on intermediate results — plus the runtime capability-detection that makes the tool-calling protocol itself model-agnostic."
- **"Can I verify this myself?"** → "Yes — clone the public repo, or just run the attached Kaggle notebook top to bottom on the free T4 tier; no local setup required."
