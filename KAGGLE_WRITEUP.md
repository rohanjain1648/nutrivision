# NutriVision Agent — An Offline, On-Device Nutrition Coach Powered by Gemma 4

### Gemma 4 sees your plate, hears your voice log, and *autonomously reasons through a toolchain* to identify, log, and coach you on your meals — with zero cloud, on-device.

**Track:** Open Innovation / Multimodal

---

## 💡 Inspiration

The trigger was local and personal, not abstract: watching people around me try to track meals — mostly home-cooked, Indian food like dal, chapati, biryani, idli — and give up within a week, because every mainstream nutrition app is built around a barcode-and-packaged-food search box that barely recognizes what's actually on the plate. You either mislabel your meal as the "closest" packaged match or give up and log nothing.

The second trigger was privacy. What you eat encodes religion, medical conditions, pregnancy, disordered eating — genuinely sensitive data — and the entire category defaults to shipping it to a cloud API. That tradeoff felt backwards: the app people need most (an always-on daily habit) is the one asking for the most trust, for the least reason.

So the question became: **what if the "database search" disappeared entirely — you just show a plate or say what you ate — and the intelligence lived entirely on your own device, so the data never has a reason to leave it?** Gemma 4's native multimodal + function-calling ability was the first time that felt buildable in a weekend, not a research project.

## The problem — the data-entry tax kills nutrition tracking

Nutrition apps don't fail because the science is hard. They fail because *logging* is a chore. To record one meal you search a database, disambiguate 40 near-identical entries, guess serving sizes, and repeat for every item — 90 seconds of friction for a result that's maybe 70% accurate. Adherence dies there. And the data you're entering — your diet — is among the most sensitive you generate: it leaks your religion, medical conditions, pregnancy, disordered-eating history. Handing that to a cloud is a real cost people feel.

So we asked: **what if you could just *show* a meal or *say* it in one breath, and an intelligent agent did all the translation, math, and coaching — entirely on your own device, so the data never leaves and it works with the Wi-Fi off?**

That is **NutriVision Agent**.

## What we built — an agent, not a captioner

The obvious build is a captioner: photo → "pizza, ~285 cal." It demos fine and uses *one* of Gemma 4's abilities. We built the harder, more valuable thing: an **autonomous agent** where Gemma 4 decides, step by step, how to fully process a meal.

Show it a plate of pizza and salad and it doesn't emit one caption — it *reasons*: identify the foods (vision) → look up each one → log both → check today's totals → assess goal progress → suggest the next meal → then coach. Nobody scripts that sequence; **Gemma chooses each tool based on what it has learned so far.**

## How Gemma 4 is the core (not a component — the whole engine)

Every capability in this project *is* Gemma 4. Remove it and nothing remains.

**1. Multimodal perception — Gemma 4 E4B.** We use Gemma 4 E4B, the multimodal build that natively handles **image, audio, and text**. The vision path turns a plate photo into a structured food list ("pizza — 2 servings"). The audio path turns a spoken sentence ("I had two chapatis and dal") into the same list via Gemma 4's audio encoder. Two senses, one model family.

**2. Native function calling — the autonomous loop.** Gemma 4 is given six tools (`lookup_nutrition`, `log_meal`, `get_daily_summary`, `check_goal_progress`, `suggest_next_meal`, `set_user_goal`) and drives them itself until it can answer. This is the "autonomous agents" pillar, delivered literally: Gemma is the planner, the tool-selector, and the communicator.

**3. Fine-tuned Gemma 4 via QLoRA + Unsloth.** We fine-tune Gemma 4 E4B with 4-bit QLoRA (Unsloth, ~12 GB VRAM / free Colab T4) on a synthetic multimodal nutrition dataset — Food-101 images mapped to a nutrition ground truth, `gTTS` voice logs for audio, simulated plate-walkthrough frames for video — adapting both vision and language layers plus cross-modal attention.

**4. Quantized Gemma, served offline.** We export the fine-tune to a **Q4_K_M GGUF** and serve it via **Ollama** on `localhost` — so a 4B Gemma runs on a laptop CPU in seconds, fully offline. The audio path runs the full Gemma 4 E4B via Unsloth on GPU. Both converge on the same Gemma-driven agent loop.

## Architecture

```
React + TS               ──HTTP──▶  FastAPI ─ agent.py (the autonomous loop)
 · macro ring                       ├─ Stage 1a: vision  → Gemma 4 (Ollama, offline)
 · live agent-trace panel           ├─ Stage 1b: audio   → Gemma 4 E4B (Unsloth, GPU)
 · daily dashboard  ◀──────────     └─ Stage 2:  function-calling loop → 6 tools
                                              │  numbers grounded in nutrition_db.py
                                              ▼
                                     Gemma 4 GGUF via Ollama — 100% on-device
```

We keep **perception and reasoning as separate stages**: Stage 1 asks Gemma exactly one thing ("list the foods you see/hear"); Stage 2 runs the tool loop on that clean text. Splitting the cognitive load is what makes a 4B model reliable at multi-step reasoning — and it makes the perceived food list a visible, trustable trace step.

## Sprint challenges & why our choices were right

**Gemma "does not support tools" — the fire we put out.** We wired Ollama's native `tools` API and hit a wall: the stock Gemma build in Ollama ships a chat template that returns `400: does not support tools`. For a function-calling submission, fatal. We refused to abandon Gemma for a tool-friendly model (the track is *about Gemma*). Instead we built a **prompt-based function-calling protocol**: on startup a probe detects tool support, and if absent the agent transparently switches to a mode where Gemma emits one JSON action per turn (`{"tool": ..., "arguments": ...}` / `{"final": ...}`), which we parse, execute, and feed back. It works on **any** Gemma build and produces an identical trace. This turned "Gemma can't tool-call here" into "NutriVision runs on any Gemma, anywhere" — a strength, not a patch.

**Two backends, on purpose.** Gemma 4's audio encoder isn't exposed through Ollama's GGUF path, so audio routes to the full Gemma 4 E4B via Unsloth, lazy-loaded and gracefully degrading (clear "needs GPU" message, UI auto-disables the mic) on CPU-only machines. Honest about the hardware it's on.

**Grounding — Gemma reasons, Python computes.** A hard architectural rule: *all nutrition numbers come from a tool, never the model's weights.* Gemma orchestrates and explains; the math is deterministic Python. That's why every figure in its replies is exactly right.

## 🚧 Challenges we ran into

Building this end-to-end — agent loop, fine-tuning pipeline, frontend, and docs — in one day, on a single consumer laptop (not a rented cloud box), meant the hardest problems weren't algorithmic, they were **resource-constrained engineering under a clock**:

- **Gemma flatly rejecting tool-calling** (detailed above) was the one that could have sunk the whole submission — a project about autonomous function calling, on a model that returned `400: does not support tools`. The fix (a runtime capability probe + a model-agnostic prompted fallback) took longer to build than the rest of the agent loop combined, but it's also the thing we're proudest of: it means the demo isn't fragile to *which* Gemma build a judge happens to pull.
- **Fitting two model paths on one 6GB-VRAM laptop.** The vision/text agent (Ollama) and the fine-tuned audio path (Unsloth) both want the GPU, and a 9.6GB quantized Gemma pull plus a 4-bit audio model don't comfortably coexist in 6GB of VRAM or ~14GB of system RAM alongside a normal dev environment. Rather than hide this, we made it a design decision: the two paths are architecturally separate, audio degrades to a clear "needs GPU" message instead of crashing, and the app still fully proves the agent loop on the CPU-only path.
- **One day is not enough time for infrastructure surprises**, and we had them anyway — disk space running out mid-model-pull, a corrupted partial install needing a clean rebuild, RAM pressure forcing a fallback between Gemma tags. None of that is glamorous, but it's the actual texture of shipping an *on-device* AI product instead of a cloud demo: the constraints are real, not simulated, and the app had to degrade honestly instead of pretending they don't exist.

## Proof it works (functionality)

Real, unedited output from our offline smoke test on a stock Gemma GGUF — no cloud, no GPU:

```
User: "I had two slices of pizza and a caesar salad for lunch."
native tools supported: False  →  PROMPTED (JSON) fallback engaged
Gemma autonomously chained 7 tool calls:
  [1] lookup_nutrition(pizza, 2)      [5] get_daily_summary()
  [2] lookup_nutrition(caesar salad)  [6] check_goal_progress()
  [3] log_meal(pizza, 532 kcal…)      [7] suggest_next_meal(1278 kcal left)
  [4] log_meal(caesar salad, 190…)
REPLY: "…totaling 722 calories and 29g protein. You're under your 2000 kcal / 100g
protein goal, with 1278 kcal and 71g protein remaining. Consider Grilled Chicken or
Grilled Salmon to hit your protein target."
```

Every number (722, 29, 1278, 71) is tool-grounded and arithmetically correct. Turn off Wi-Fi and it still runs — the clearest possible proof of "edge, offline."

## Why it fits the track & matters

| Pillar | Delivered by |
| --- | --- |
| Native function calling / autonomous agents | Gemma-driven 7-call loop (native + prompted engines) |
| Vision-to-text | Gemma 4 plate-photo → food list |
| Edge / offline | Gemma GGUF via Ollama, local journal, no network |

**Impact:** by collapsing the data-entry tax to "snap or speak," and keeping the most sensitive personal data fully on-device, NutriVision Agent makes consistent, private nutrition tracking realistic — for privacy-conscious users, low-connectivity regions, and anyone whom cloud health apps have failed. It's also a reusable foundation: the same agent + tool pattern generalizes to any on-device multimodal assistant.

## Links
- **Code (Source of Truth):** https://github.com/rohanjain1648/nutrivision
- **Live Demo:** https://youtu.be/5B8xQbtl-Qk
- **Deep-dive blog:** `BLOG.md` in the repo · **Setup & deployment:** `README.md`, `DEPLOYMENT.md`

*Built with Gemma 4 E4B · Unsloth · Ollama · React. Nutrition values are estimates for informational use, not medical advice.*
