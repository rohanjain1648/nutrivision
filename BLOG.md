# Teaching a 3-Billion-Parameter Model to Coach You Through Dinner — Offline

### How we turned Gemma 4 into an autonomous, on-device nutrition agent that sees your plate, hears your voice, and reasons through a toolchain — without ever touching the cloud.

> Built for the **Open Innovation / Multimodal Track** — a wildcard for deep technical execution showcasing Gemma 4's native function calling, vision-to-text, and edge capabilities running offline.

---

## Part 1 — The Story: why nutrition apps quietly fail everyone

Picture the last time you tried to log a meal.

You open the app. You search "pizza." Forty-two results appear — *Pizza, cheese, frozen* / *Pizza, meat, thin crust* / *Pizza Hut® Personal Pan®*. You guess. You pick a serving size from a dropdown that offers "1 slice (1/8 of 14" pie)" and hope your slice was that slice. You do this four more times for the salad, the dressing, the soda, the two bites of your friend's dessert. Ninety seconds later you've logged something that's *maybe* 70% accurate, and tomorrow you won't bother.

This is the dirty secret of nutrition tracking: **the bottleneck was never the nutrition science. It was the data-entry tax.** Every gram of friction between "I ate something" and "it's logged" is where adherence dies. Study after study shows the same thing — people don't quit because they stop caring; they quit because logging is a chore that demands they translate a messy, sensory, real-world experience (a plate of food) into a rigid database query.

So we asked a different question. Not *"how do we build a better food database?"* — the world has plenty. Instead:

> **What if you could just *show* your meal to something intelligent, or *tell* it in one breath — and it did all the translation, math, and coaching for you? And what if that something lived entirely on your device, so it worked on a plane, in a basement gym, or in a country where you don't trust a cloud with your health data?**

That question has a name now. We call it **NutriVision Agent**.

> 📸 **[Screenshot placeholder: the NutriVision Agent home screen — calorie ring, "On-device · gemma4:e4b" badge, upload panel]**

---

## Part 2 — The reframe: from "caption the food" to "run an agent"

The obvious version of this project is a **captioner**: photo in → "That's a pizza, ~285 calories" out. It demos fine. It also loses this hackathon, because it uses exactly *one* of Gemma 4's interesting capabilities and every team can build it.

The track rewards three things: **native function calling (autonomous agents)**, **vision-to-text**, and **edge/offline**. So we designed for all three at once — and the natural shape that emerges isn't a captioner, it's an **agent**.

Here's the difference, concretely. When you show NutriVision a plate of pizza and a salad, it doesn't emit one caption. It *thinks*:

1. "Let me identify what's on this plate." → **vision**
2. "Pizza — let me look up its nutrition." → **tool call**
3. "Caesar salad — look that up too." → **tool call**
4. "Now log both to today's journal." → **two tool calls**
5. "Where does that put them for the day?" → **tool call**
6. "Are they on track for their goal?" → **tool call**
7. "They have calories left — what should they eat next?" → **tool call**
8. "Now I can coach them." → **final answer**

Nobody scripted that sequence. **Gemma decided it**, one step at a time, choosing which tool to reach for based on what it had learned so far. That is the entire pitch of "autonomous agents," and it is exactly what we captured — live, offline — in our smoke test (real, unedited output):

```text
FULL AGENT LOOP (text meal log: "I had two slices of pizza and a caesar salad for lunch.")
   native tools supported: False  ->  PROMPTED (JSON) fallback mode
   rounds=8  trace steps=7
     [1] lookup_nutrition({"food_name": "pizza", "servings": 2})
     [2] lookup_nutrition({"food_name": "caesar salad", "servings": 1})
     [3] log_meal({"food_name": "pizza", "calories": 532, "protein_g": 22.0, ...})
     [4] log_meal({"food_name": "caesar salad", "calories": 190, "protein_g": 7.0, ...})
     [5] get_daily_summary({})
     [6] check_goal_progress({})
     [7] suggest_next_meal({"remaining_calories": 1278, "prefer_high_protein": true})
   REPLY:
   "You've logged two slices of pizza and a caesar salad, totaling 722 calories and
    29 grams of protein. You're currently under your 2000 calorie goal and 100g protein
    goal, with 1278 calories and 71g of protein remaining. Consider adding a high-protein
    option like Grilled Chicken or Grilled Salmon to reach your protein target."
```

Every number in that reply — 722, 29, 1278, 71 — came from a tool, not from the model's imagination. That grounding is the whole game (more on why below).

> 📸 **[Screenshot placeholder: the "Agent reasoning · 7 autonomous tool calls" trace panel showing steps 1–7 with icons]**

---

## Part 3 — Technical deep dive & the decisions behind it

### The architecture at a glance

```
┌────────────────────────┐        ┌──────────────────────────────────┐
│  React + TS            │  HTTP  │  FastAPI backend                 │
│  · live macro ring     │ ─────▶ │  agent.py  ← the autonomous loop │
│  · agent-trace panel   │        │    ├─ Stage 1a: vision (Ollama)  │
│  · daily dashboard     │ ◀───── │    ├─ Stage 1b: audio  (Unsloth) │
└────────────────────────┘        │    └─ Stage 2:  tool-calling loop│
                                   │            │                     │
                                   │            ▼                     │
                                   │   tools.py (6 functions)         │
                                   │   nutrition_db.py (local KB)     │
                                   └──────┬───────────────┬───────────┘
                                          │ vision+tools  │ audio (GPU)
                                          ▼               ▼
                                   ┌─────────────┐  ┌──────────────────┐
                                   │ Ollama      │  │ Unsloth /        │
                                   │ Gemma 4 GGUF│  │ fine-tuned Gemma │
                                   │ on-device   │  │ (audio encoder)  │
                                   └─────────────┘  └──────────────────┘
```

Let me walk through the decisions that shaped this — including the one that nearly broke the project and became its best story.

---

### Decision 1 — Offline-first, via Ollama. The "edge" pillar isn't a checkbox; it's the point.

We could have called a hosted API and moved faster. We deliberately didn't, for three reasons:

- **Privacy is the product.** Your diet reveals your religion, your medical conditions, your pregnancy, your eating disorder recovery. This is among the most sensitive data a person generates, and the honest answer to "where does it go?" should be **"nowhere."**
- **The demo is undeniable.** During judging you can turn off Wi-Fi and the app keeps working. There is no more convincing proof of "edge capabilities running offline" than pulling the plug and watching it not care.
- **It's genuinely deployable.** A 4B model quantized to Q4 runs on a laptop CPU in a few seconds per turn — no GPU, no bill, no rate limit.

We chose **Ollama** as the runtime: it serves a GGUF-quantized Gemma over a local HTTP API on `localhost:11434`, handles the multimodal image path, and (in principle) exposes a tool-calling API. Our entire backend talks to `http://localhost:11434` — every byte stays on the machine.

### Decision 2 — Two model backends, on purpose (and why that's not a hack)

Here's a subtlety most teams miss: **Gemma 4's audio encoder isn't exposed through Ollama's GGUF path.** Vision and text are; audio isn't (yet). We had a choice — drop voice logging, or route it somewhere that *can* do audio.

We split the pipeline by modality:

| Path | Runtime | Needs GPU? | Why |
| --- | --- | --- | --- |
| Vision + text + **tool calling** | **Ollama** (GGUF) | No — CPU is fine | The everyday, fully-offline path judges run on a laptop |
| **Audio** (voice meal logs) | **Unsloth** + our fine-tuned Gemma 4 | Yes | Gemma's audio encoder only lives in the full model |

Both paths converge on the *same* agent loop. Whether a food list came from a photo (Ollama vision) or a spoken sentence (Unsloth audio), it's folded into the user turn and handed to the identical tool-calling engine. The `audio_backend.py` module **lazy-loads** the heavy model only when the first voice request arrives, and **degrades gracefully** on CPU-only machines — it returns a clear "needs a GPU" message instead of crashing, and the UI auto-disables the mic button. This is the difference between a demo and a system: it's honest about what it can do on the hardware it's actually running on.

> 📸 **[Screenshot placeholder: the voice-log recorder in the UI — mic button + "🎤 Heard in your voice log: ..." line]**

### Decision 3 — The war story: when Gemma "doesn't support tools"

This is the decision I'm proudest of, because it started as a failure.

We wired up Ollama's native `tools` API — the clean, OpenAI-style path where you pass JSON schemas and the model returns structured `tool_calls`. We ran the smoke test. And got:

```json
{"error": "registry.ollama.ai/library/gemma4:e4b does not support tools"}
```

A 400. The stock Gemma 3 build in Ollama ships a chat template **without** tool-calling support. For a project whose headline is *"native function calling,"* this is a five-alarm fire.

We had two bad options and one good one:
- ❌ Swap to a non-Gemma model that supports tools — but the track is *about Gemma*.
- ❌ Wait for / build a custom Gemma GGUF with a tool template — brittle, time-expensive, and still fails on any judge's stock install.
- ✅ **Implement function calling ourselves, as a protocol on top of plain text generation** — model-agnostic, works on *every* Gemma build, native or not.

So we built a **prompt-based function-calling engine** with automatic capability detection. On startup, `ollama_client.supports_tools()` fires a tiny probe request; if it sees the "does not support tools" 400, the agent transparently switches modes. In prompted mode, the system prompt hands Gemma a strict contract:

```text
PROTOCOL — every message you send must be a SINGLE JSON object, nothing else:
  To call a tool:   {"tool": "<name>", "arguments": { ... }}
  To finish:        {"final": "<your concise coaching message>"}
Call ONE tool per message. After each tool call I return the result, then you decide the next action.
```

The loop parses each response with a resilient JSON extractor (handles code fences, prose bleed, and stray tokens), executes the requested tool, feeds the result back as the next turn, and repeats until Gemma emits `{"final": ...}`. Crucially, **the trace it produces is identical** to what the native path would produce — the frontend doesn't know or care which engine ran.

The payoff: that clean 7-step autonomous run you saw above? It came out of the *fallback* engine, on a stock `gemma4:e4b`, offline. We turned "Gemma doesn't support tools" into "NutriVision runs on any Gemma, anywhere." That's not a workaround; that's the feature.

### Decision 4 — Two-stage perception: don't ask one prompt to do two jobs

We keep **vision-to-text** and **tool-calling** as separate stages rather than cramming an image + tool schemas into a single mega-prompt. Stage 1 asks Gemma exactly one thing — *"look at this plate, list the foods and servings"* — and nothing else. Stage 2 takes that clean text list and runs the agent loop.

Why: multimodal + multi-step tool reasoning in a single call is where small models get confused and hallucinate. Splitting the cognitive load makes each stage reliable, and it has a lovely side effect — the extracted food list becomes a visible trace step (`👁️ Seen on your plate`), so users can *see and trust* what the model perceived before any numbers are computed.

### Decision 5 — Grounding: the model may reason, but it may not do arithmetic

An LLM guessing "pizza is about 300 calories" is a liability. So we made a hard rule enforced by architecture, not just prompting: **all nutrition numbers come from a tool, never from the model's weights.** `lookup_nutrition` queries a local knowledge base (`nutrition_db.py`) with exact → alias → fuzzy matching; `log_meal`, `get_daily_summary`, and `check_goal_progress` do the math in Python. Gemma's job is *orchestration and communication* — decide what to look up, what to log, and how to explain it kindly. The determinism lives in code; the intelligence lives in the model. That's why the reply's 722 / 29 / 1278 are exactly right and always will be.

### Decision 6 — The fine-tune, and honestly, when you don't need it

The parent repo fine-tunes Gemma 4 E4B with **QLoRA via Unsloth** (4-bit, ~12GB VRAM, free Colab T4), on a synthetic multimodal dataset — Food-101 images mapped to a nutrition ground truth, `gTTS` voice logs for audio, and simulated plate-walkthrough frames for video — then exports a **Q4_K_M GGUF** for Ollama. The fine-tune sharpens the JSON style and unlocks the audio path.

But here's the intellectually honest part we put front-and-center: **the agent architecture doesn't depend on the fine-tune.** Vision, function calling, the full autonomous loop, and offline inference all run on stock `gemma4:e4b`. The fine-tune is *polish* — better domain answers and voice logging — not a *prerequisite*. A judge can `ollama pull gemma4:e4b` and see the whole thing work in five minutes. That lowers the bar to *believing* us, which matters more than any benchmark.

### Decision 7 — A frontend that makes the invisible visible

The model's reasoning is the star, so the UI's job is to *show* it. Built in **React + TypeScript + Vite**, the interface has three deliberate elements:

- A **macro ring** — a calorie progress ring (the headline number) plus a labeled protein bar and carb/fat/fiber cards underneath, animated with Framer Motion as real totals land. Every color maps to one specific quantity — nothing decorative.
- The **agent-trace panel** — every tool call rendered as it happens, with icons and human labels. This is the "wow, it's actually reasoning" moment for judges.
- A **live daily dashboard** — totals, goal bars, remaining budget, updated in a single round-trip because the backend returns the fresh summary alongside the agent reply.

> 📸 **[Screenshot placeholder: full app view — trace panel on the left, macro ring + daily dashboard on the right]**

---

## Part 4 — How it maps to the track, pillar by pillar

| Track pillar | Where it lives | Proof |
| --- | --- | --- |
| **Native function calling / autonomous agents** | `agent.py` — native + prompted engines, 6 tools | The real 7-call unscripted trace above |
| **Vision-to-text** | Stage-1 vision via Ollama | `👁️ Seen on your plate` trace step |
| **Edge / offline** | Ollama GGUF, local JSON journal, no network | Turn off Wi-Fi; it still runs |

---

## Part 5 — What broke, what we learned

- **"Supports tools" is a lie you must verify.** Model capability ≠ runtime capability. The same Gemma that tool-calls beautifully via one API is rejected by another. Probe at runtime; never assume.
- **Small models want small jobs.** Every time we split a prompt into narrower single-purpose calls, reliability jumped. The agent pattern isn't just elegant — for a 4B model it's *necessary*.
- **Grounding beats scale.** We got trustworthy nutrition numbers out of a 4B model not by making it bigger, but by refusing to let it do the math.
- **Offline is a forcing function for good engineering.** No cloud means no hiding latency, no infinite context, no "the API will handle it." It made every decision sharper.

## Part 6 — Where this goes next

- **Remote-audio passthrough** so a phone can offload voice logs to a GPU box via one env var.
- **Barcode + portion estimation** to shrink the last mile of accuracy.
- **A weekly coach** — the same agent, more tools, reasoning over trends instead of a single meal.
- **On-device continual personalization** — a LoRA that learns *your* portions over time, still never leaving your device.

## Try it yourself (5 minutes, fully offline)

```bash
ollama pull gemma4:e4b
cd backend  && pip install -r requirements.txt && uvicorn main:app --port 8000
cd frontend && npm install && npm run dev     # http://localhost:5173
```

Snap a plate. Or just type *"I had two chapatis and dal."* Watch a 3-billion-parameter model, running on your own machine with the network off, reason its way through dinner — and coach you like it's been doing it for years.

That's NutriVision Agent. **The intelligence is on your device. The data never leaves it. And the model does the hard part, so you don't have to.**

---

*Built with Gemma 4 · Unsloth · Ollama · React. Nutrition values are estimates for informational use, not medical advice.*
