# 🥗 NutriVision Agent

**An offline, on-device autonomous nutrition coach built around Gemma 4's native function calling.**

[![Model: Gemma 4 E4B](https://img.shields.io/badge/Model-Gemma%204%20E4B-4285F4?style=flat-square)](https://huggingface.co/google/gemma-4-E4B-it)
[![Fine-tuned with Unsloth](https://img.shields.io/badge/Fine--tuned%20with-Unsloth-orange?style=flat-square)](https://unsloth.ai)
[![Runtime: Ollama](https://img.shields.io/badge/Runtime-Ollama-000000?style=flat-square)](https://ollama.com)
[![Offline](https://img.shields.io/badge/Network-100%25%20Offline-34d399?style=flat-square)]()

> Built for Kaggle's **Open Innovation / Multimodal Track** — a wildcard track for deep technical execution, judged on Gemma Integration, Innovation & Impact, Functionality, and Presentation.

NutriVision Agent doesn't caption a photo and stop. It **sees your plate**, then **autonomously chains a toolchain** — identify → look up nutrition → log to your journal → check goal progress → suggest your next meal — and coaches you, grounded entirely in real calculations. All reasoning runs **100% offline** through Ollama, so it works with no network at all, keeps your data private, and needs no cloud API key.

---

## Table of contents
1. [Kaggle submission at a glance](#kaggle-submission-at-a-glance)
2. [What it does](#what-it-does)
3. [How Gemma 4 is actually used](#how-gemma-4-is-actually-used)
4. [Architecture](#architecture)
5. [Repository structure](#repository-structure)
6. [Quickstart](#quickstart)
7. [Configuration](#configuration)
8. [Relationship between the fine-tune and the app](#relationship-between-the-fine-tune-and-the-app)
9. [Notes](#notes)

---

## Kaggle submission at a glance

Kaggle's Open Innovation track requires three attached assets, and this repo is organized so each one is easy to find:

| Required asset | Where it lives | Notes |
| --- | --- | --- |
| **Kaggle Writeup** | [`KAGGLE_WRITEUP.md`](KAGGLE_WRITEUP.md) | Under the 1,500-word cap; structured for the rubric below. Paste directly into the Kaggle Writeup editor. |
| **Public Code Repository** | this repo (`nutrivision-agent/`) | The "source of truth" — every claim in the writeup is verifiable against the code here. |
| **Live Demo / Clonable Notebook** | [`demo/nutrivision_agent_demo.ipynb`](demo/nutrivision_agent_demo.ipynb) · [Demo video](https://youtu.be/5B8xQbtl-Qk) | Runs the full agent loop on Kaggle's free T4, no local setup required. See also [`demo/VIDEO_SCRIPT.md`](demo/VIDEO_SCRIPT.md) (90s teaser) and [`demo/VIDEO_PITCH_SCRIPT.md`](demo/VIDEO_PITCH_SCRIPT.md) (full 6-minute pitch). |

```mermaid
graph LR
    Repo["Public Code Repository<br/>(this repo)"] -->|"proves every claim"| Writeup["Kaggle Writeup<br/>KAGGLE_WRITEUP.md"]
    Repo -->|"reproducible, zero setup"| Notebook["Clonable Notebook<br/>demo/nutrivision_agent_demo.ipynb"]
    Notebook -->|"attached as Live Demo"| Writeup
    Video["Video Pitch<br/>demo/VIDEO_PITCH_SCRIPT.md"] -->|"attached as Live Demo"| Writeup
    Writeup -->|"scored against"| Rubric["Judging Rubric"]
    Rubric --> R1["Gemma Integration — 30%"]
    Rubric --> R2["Innovation & Impact — 30%"]
    Rubric --> R3["Functionality — 20%"]
    Rubric --> R4["Presentation & Writeup — 20%"]
```

### How this repo answers each rubric line
- **Gemma Integration (30%)** — see [How Gemma 4 is actually used](#how-gemma-4-is-actually-used) below: four distinct, load-bearing uses of Gemma 4, not one wrapper call.
- **Innovation & Impact (30%)** — an autonomous agent, not a captioner; see the reframe argument in `BLOG.md` and `KAGGLE_WRITEUP.md`.
- **Functionality (20%)** — a real, verified, unedited trace is quoted in [Architecture](#architecture) below and reproduced live in the notebook.
- **Presentation & Writeup (20%)** — `KAGGLE_WRITEUP.md` (word-capped, rubric-structured) plus this README, `BLOG.md`, and two video scripts.

## What it does

Show NutriVision a meal photo, or say what you ate, and it:

1. **Perceives** the input — a plate photo (Gemma 4 vision) or a voice log (Gemma 4 E4B audio, via the fine-tune).
2. **Reasons autonomously** — Gemma is handed a set of tools and decides, on its own, which to call and in what order: look up nutrition → log the meal → check today's totals → check goal progress → suggest what's next.
3. **Coaches** — a final natural-language reply, grounded entirely in tool results, never invented.

Every tool call Gemma makes is rendered live in the UI as it happens (`AgentTrace.tsx`) — the "autonomous agent" pillar made visible, not just architected.

## How Gemma 4 is actually used

"We used Gemma" is a claim every entrant can make. This section is the receipts — exactly where and how, at the code level, across four distinct capabilities.

### 1. Multimodal perception — vision-to-text
When a meal photo is submitted, `agent.py`'s `describe_image()` sends it to Gemma 4 through Ollama's chat API, attaching the image as base64 on the message's `images` field:
```python
msg = {"role": "user", "content": VISION_PROMPT, "images": [oc.encode_image(image_bytes)]}
result = oc.chat([msg], tools=None)
```
Gemma returns a structured food list ("pizza — 2 servings"), which becomes the input to the reasoning stage. This is a single, narrow prompt — Gemma is asked to do exactly one thing (perceive), not perceive *and* reason in the same call, which keeps a compact model reliable.

### 2. Native function calling — the agentic core
`tools.py` defines six tools as JSON schemas (`TOOL_SCHEMAS`) — `lookup_nutrition`, `log_meal`, `get_daily_summary`, `check_goal_progress`, `suggest_next_meal`, `set_user_goal` — passed to Gemma via Ollama's `tools` parameter. When supported, Gemma's response includes a `tool_calls` array: the model choosing, unprompted, which function to invoke and with what arguments. `agent.py`'s `_native_loop()` executes each call and feeds the result back as a `role: "tool"` message, repeating until Gemma responds with plain text.

### 3. Prompt-based function calling — the fallback that proves it works on any Gemma build
A stock `gemma4:e4b` pull rejects Ollama's native `tools` field outright:
```
400 — "does not support tools"
```
Rather than require one specific blessed build, `ollama_client.supports_tools()` probes this at runtime, and `agent.py`'s `_prompted_loop()` falls back to a **prompt-engineered protocol**: Gemma emits one JSON object per turn — `{"tool": "...", "arguments": {...}}` to act, `{"final": "..."}` to answer — parsed, executed, and fed back exactly like the native path. Both loops produce an identical trace shape. **Verified live:** a stock `gemma4:e4b`, fully offline, autonomously chained **7 tool calls** for one meal log:

```
INPUT   "I had two slices of pizza and a caesar salad for lunch."
native tools supported: false → prompted fallback engaged

 [1] lookup_nutrition(pizza, servings=2)
 [2] lookup_nutrition(caesar salad, servings=1)
 [3] log_meal(pizza, 532 kcal, ...)
 [4] log_meal(caesar salad, 190 kcal, ...)
 [5] get_daily_summary()
 [6] check_goal_progress()
 [7] suggest_next_meal(remaining=1278)

REPLY   "You've logged two slices of pizza and a caesar salad, totaling 722 calories
         and 29g protein. You're under your 2000 kcal / 100g protein goal, with
         1278 kcal and 71g protein remaining. Consider Grilled Chicken or Grilled
         Salmon to hit your protein target."
```
Every number in that reply — 722, 29, 1278, 71 — came from a tool, not the model's imagination. Reproduce this yourself with `python backend/smoke_test.py` or the attached notebook.

### 4. QLoRA fine-tuning via Unsloth — the domain adaptation
The parent repo's `train_nutrivision.py` fine-tunes Gemma 4 E4B with 4-bit QLoRA on a free Colab T4 (~12GB VRAM):

| Setting | Value |
| --- | --- |
| LoRA rank / alpha | 16 / 16, rsLoRA (rank-stabilized) |
| Adapted layers | vision + language + attention + MLP |
| Precision | 4-bit (QLoRA), bf16/fp16 compute |
| Dataset | 800 image samples (Food-101), 400 audio samples (synthesized voice logs), 200 video samples (simulated plate walkthroughs) — built by `dataset_builder.py` |
| Export | merged 16-bit or Q4_K_M **GGUF**, registered with Ollama via `backend/Modelfile` |

Fine-tuning sharpens the JSON output style and unlocks the audio path (see below) — but **every capability above already runs on a stock, untrained `gemma4:e4b` pull.** Fine-tuning is quality polish, never a prerequisite. See [Relationship between the fine-tune and the app](#relationship-between-the-fine-tune-and-the-app).

### 5. Audio — Gemma 4 E4B's native audio encoder
Voice meal logs are transcribed by the **actual fine-tuned Gemma 4 E4B model**, loaded via Unsloth (`audio_backend.py`), because Gemma's audio encoder isn't exposed through Ollama's GGUF serving path. This requires a CUDA GPU — a real, disclosed constraint, not hidden: `audio_backend.is_available()` reports a clear "needs a GPU" message and the UI disables the mic button gracefully when none is present. Vision and text need no GPU at all.

### 6. Grounded, constrained generation
The system prompt is explicit: Gemma must never invent a nutrition number, only report what a tool returned. This is enforced architecturally — `lookup_nutrition`, `log_meal`, `get_daily_summary`, and `check_goal_progress` do all arithmetic in Python against a local knowledge base (`nutrition_db.py`). Gemma's job is orchestration and communication across many turns while respecting that constraint.

## Architecture

### System overview
```mermaid
graph TB
    subgraph Client["🖥️ Client — React + TypeScript"]
        UI["Upload Panel<br/>photo · voice · text"]
        Trace["Agent Trace Panel"]
        Dash["Daily Dashboard + Macro Ring"]
    end

    subgraph Backend["⚙️ FastAPI Backend"]
        Main["main.py — REST endpoints"]
        Agent["agent.py — autonomous tool-calling loop"]
        Tools["tools.py — 6 agent tools"]
        DB[("nutrition_db.py<br/>local knowledge base")]
        Journal[("journal_state.json<br/>local file")]
    end

    subgraph Inference["🧠 Inference"]
        Ollama["Ollama :11434<br/>Gemma 4 GGUF — CPU, offline"]
        Unsloth["Unsloth<br/>Gemma 4 E4B — GPU, audio only"]
    end

    UI -->|"multipart/form-data"| Main
    Main --> Agent
    Agent -->|"vision + tool calls"| Ollama
    Agent -->|"speech-to-text"| Unsloth
    Agent --> Tools
    Tools --> DB
    Tools --> Journal
    Main --> Trace
    Main --> Dash
```

### One agent turn, sequenced
```mermaid
sequenceDiagram
    actor User
    participant FE as React Frontend
    participant API as FastAPI (main.py)
    participant Agent as agent.py
    participant Gemma as Gemma 4 (Ollama)
    participant Tools as tools.py

    User->>FE: uploads meal photo, taps Analyze
    FE->>API: POST /api/agent (image)
    API->>Agent: run_agent(text, image_bytes)
    Agent->>Gemma: vision prompt + image (Stage 1)
    Gemma-->>Agent: "pizza — 2 servings\ncaesar salad — 1 serving"
    Agent->>Gemma: tool schemas + perceived content (Stage 2)
    loop autonomous tool-calling
        Gemma-->>Agent: tool_call — lookup_nutrition("pizza", 2)
        Agent->>Tools: lookup_nutrition(pizza, 2)
        Tools-->>Agent: calories 532, protein_g 22, ...
        Agent->>Gemma: tool result
        Gemma-->>Agent: tool_call — log_meal(...)
        Agent->>Tools: log_meal(...)
        Tools-->>Agent: logged true
        Note over Gemma,Agent: repeats for each food item,<br/>then get_daily_summary,<br/>check_goal_progress, suggest_next_meal
    end
    Gemma-->>Agent: final reply (no tool call)
    Agent-->>API: reply, trace, summary
    API-->>FE: JSON response
    FE-->>User: coach reply + live trace + dashboard update
```

### Tool-calling engine selection — native vs. prompted fallback
```mermaid
stateDiagram-v2
    [*] --> ProbeCapability
    ProbeCapability --> NativeToolsAPI: Ollama accepts the `tools` field
    ProbeCapability --> PromptedFallback: 400 "does not support tools"

    state NativeToolsAPI {
        [*] --> SendToolSchemas
        SendToolSchemas --> ParseToolCalls
        ParseToolCalls --> ExecuteTools
        ExecuteTools --> SendToolSchemas: more tools needed
        ExecuteTools --> [*]: final answer
    }

    state PromptedFallback {
        [*] --> EmitJSONAction
        EmitJSONAction --> ParseJSON
        ParseJSON --> ExecuteTool
        ExecuteTool --> EmitJSONAction: tool action
        ExecuteTool --> [*]: final action
    }

    NativeToolsAPI --> [*]
    PromptedFallback --> [*]
```

### Fine-tuning pipeline (parent repo → this app)
```mermaid
flowchart LR
    A["dataset_builder.py<br/>800 image · 400 audio · 200 video samples"] --> B["train.jsonl / eval.jsonl"]
    B --> C["train_nutrivision.py<br/>QLoRA via Unsloth, r=16 α=16 rsLoRA"]
    C --> D["nutrivision_adapter/<br/>LoRA weights"]
    D --> E["hf_export.py<br/>merge to 16-bit"]
    D --> F["save_pretrained_gguf()<br/>Q4_K_M quantization"]
    F --> G["backend/Modelfile"]
    G --> H["ollama create nutrivision"]
    H --> I["Served at localhost:11434<br/>— same agent.py loop"]
```

### Backend module dependencies
```mermaid
graph TD
    subgraph backend["backend/"]
        main["main.py"]
        agent["agent.py"]
        ollama_client["ollama_client.py"]
        tools["tools.py"]
        nutrition_db["nutrition_db.py"]
        audio_backend["audio_backend.py"]
        smoke_test["smoke_test.py"]
    end
    main --> agent
    main --> tools
    main --> audio_backend
    agent --> ollama_client
    agent --> tools
    agent --> audio_backend
    tools --> nutrition_db
    smoke_test --> agent
    smoke_test --> ollama_client
```

### Frontend component tree
```mermaid
graph TD
    App --> UploadPanel
    App --> AgentTrace
    App --> DailyDashboard
    DailyDashboard --> MacroRing
```

## Repository structure

```
nutrivision-agent/
├── backend/
│   ├── main.py              # FastAPI app — REST endpoints
│   ├── agent.py              # the autonomous tool-calling loop (native + prompted)
│   ├── ollama_client.py       # Ollama HTTP client + capability probe
│   ├── audio_backend.py       # Gemma 4 E4B audio transcription (Unsloth, GPU)
│   ├── tools.py               # 6 agent tools
│   ├── nutrition_db.py        # local nutrition knowledge base
│   ├── smoke_test.py          # reproduces the verified end-to-end trace
│   ├── Modelfile               # registers a fine-tuned Gemma GGUF with Ollama
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── App.tsx
│       ├── api.ts
│       ├── types.ts
│       └── components/
│           ├── UploadPanel.tsx
│           ├── AgentTrace.tsx
│           ├── DailyDashboard.tsx
│           └── MacroRing.tsx
├── demo/
│   ├── nutrivision_agent_demo.ipynb   # clonable Kaggle notebook (T4)
│   ├── VIDEO_SCRIPT.md                 # 90-second teaser script
│   └── VIDEO_PITCH_SCRIPT.md           # full 6-minute pitch script
├── BLOG.md                   # long-form technical deep dive
├── KAGGLE_WRITEUP.md          # the submitted writeup (word-capped)
└── DEPLOYMENT.md              # run & deployment guide
```

## Quickstart

### 0. Prerequisites
- [Ollama](https://ollama.com) installed and running (`ollama serve`)
- Python 3.10+ and Node 18+
- A CUDA GPU **only** if you want the voice-log path — vision and text need none

### 1. Get a Gemma model into Ollama
```bash
# Fastest path to demo — a stock Gemma 4 multimodal build (vision + tools):
ollama pull gemma4:e4b

# OR register YOUR fine-tuned NutriVision GGUF (from train_nutrivision.py):
cd backend
ollama create nutrivision -f Modelfile
export NUTRIVISION_MODEL=nutrivision   # Windows: $env:NUTRIVISION_MODEL="nutrivision"
```

> **On function calling:** stock `gemma4:e4b` in Ollama ships a chat template that
> **rejects** the native `tools` API (`does not support tools`). NutriVision detects
> this at runtime and transparently falls back to a **prompt-based JSON tool protocol**
> that works on *any* Gemma build. Verified: a stock `gemma4:e4b` autonomously chains
> 7 tool calls per meal, offline. No custom GGUF required.

### 2. Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### 3. Verify (optional but recommended)
```bash
python backend/smoke_test.py
```
Reproduces the exact trace quoted above against your local Ollama.

### 4. Frontend
```bash
cd frontend
npm install
npm run dev        # http://localhost:5173
```

Open the app, snap a meal photo (or type "I had two chapatis and dal"), and watch the agent autonomously log it and coach you — while the daily dashboard updates live.

## Configuration

| Var | Default | Purpose |
| --- | --- | --- |
| `OLLAMA_HOST` | `http://localhost:11434` | Where Ollama is served |
| `NUTRIVISION_MODEL` | `gemma4:e4b` | The Ollama model tag to use |
| `NUTRIVISION_ADAPTER` | `nutrivision_adapter` | Path to the fine-tuned adapter (audio path) |
| `NUTRIVISION_BASE` | `unsloth/gemma-4-E4B-it` | Base model fallback for the audio path |

## Relationship between the fine-tune and the app

This app is the **product layer** on top of the fine-tuning pipeline in the parent repo:
- `dataset_builder.py` → multimodal dataset (image / audio / video)
- `train_nutrivision.py` → QLoRA fine-tune + **GGUF export** (feeds `backend/Modelfile`)
- **`nutrivision-agent/`** (this folder) → the offline agentic web app — runs completely on a stock, untrained Gemma pull; the fine-tune is optional quality polish and the audio-path prerequisite

## Notes

- Nutrition values are estimates from a local knowledge base — informational, not medical advice.
- The daily journal is a local JSON file (`backend/journal_state.json`); "Reset today" clears it for clean demos.
