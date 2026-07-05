# 🚀 NutriVision Agent — Deployment Strategy

This doc answers two things: **(A)** how to deploy for the hackathon demo, and **(B)** whether you need to train anything on Colab.

---

## TL;DR

- **You do NOT need to train anything to have a working, winning demo.** The agent architecture (native function calling + vision-to-text + offline) works out of the box with stock `gemma4:e4b` in Ollama.
- **Training on Colab is OPTIONAL polish** that upgrades two things: (1) domain-tuned nutrition answers, and (2) the **audio/voice-log** path (Gemma's audio encoder is only in the fine-tune, served via Unsloth on a GPU).
- The two modalities run on two backends by design:

| Path | Backend | Needs GPU? | Where it runs |
| --- | --- | --- | --- |
| Vision + text + **tool calling** | Ollama (GGUF) | No (CPU ok, slower) | Judge's laptop, fully offline |
| **Audio** voice logs | Unsloth (fine-tuned Gemma 4) | **Yes** | Colab / GPU box |

---

## A. Deployment options (ranked for a hackathon)

### Option 1 — Local offline demo (recommended, strongest "edge" story)
Everything on one machine, no cloud. This is the most on-brand for the track.

```bash
# 1. Model into Ollama (once)
ollama pull gemma4:e4b            # or: ollama create nutrivision -f backend/Modelfile

# 2. Backend
cd backend && pip install -r requirements.txt && uvicorn main:app --port 8000

# 3. Frontend
cd frontend && npm install && npm run build && npm run preview   # or: npm run dev
```

Talking point for judges: pull the network cable / turn off Wi-Fi and it **still works**. That's the edge/offline pillar, live.

> Note: on a CPU-only laptop, `gemma4:e4b` inference is a few seconds per turn — fine for a demo. A GPU makes it instant.

### Option 2 — Two-tier (offline vision box + GPU audio)
Run the offline app on your laptop (Option 1) and point audio at a GPU:
- Deploy the **same `backend/`** on a Colab/GPU instance with `torch`+`unsloth` installed and the fine-tuned adapter present. The audio path (`audio_backend.py`) activates automatically when CUDA is detected.
- Expose it (e.g. Colab + `cloudflared`/`ngrok`) and set the laptop's `NUTRIVISION_AUDIO_URL` to it (see "Wiring audio remotely" below).

### Option 3 — Cloud-hosted web app (for a shareable link)
If you want a public URL judges can open:
- **Frontend** → Vercel / Netlify (static build: `npm run build` → `frontend/dist`).
- **Backend + Ollama** → a small GPU VM (Fly.io GPU, Render, RunPod, or a Lambda/Vast.ai box) running `ollama serve` + `uvicorn`. Point the frontend's `/api` at it.
- This loses the "pure offline" flourish, so keep Option 1 as your live demo and Option 3 as the "try it yourself" link.

### Frontend production build
```bash
cd frontend
npm run build      # outputs frontend/dist  (static, deploy anywhere)
```
For a non-proxied deploy, set the API base in `src/api.ts` (`const BASE`) to your backend URL.

---

## B. Do you need to train on Colab?

**Short answer: not for the core demo. Yes, if you want the fine-tuned model and/or the audio feature.**

### What works with NO training
- Vision-to-text (Gemma sees the plate)
- Native **function calling** / the whole autonomous agent loop
- Offline on-device inference
- The web app, dashboard, agent-trace panel

All of that runs on stock `gemma4:e4b`. **This alone is a complete Open-Innovation/Multimodal entry.**

### What training ADDS (the optional Colab step)
Run the existing pipeline in the parent repo on a Colab **T4 (free)** or better:

```bash
python dataset_builder.py        # builds the multimodal dataset
python train_nutrivision.py      # QLoRA fine-tune + GGUF export (~30-60 min on T4)
```

This produces:
1. `nutrivision_adapter/` — the fine-tuned LoRA (used by the **audio** path via Unsloth).
2. `nutrivision_gguf/…Q4_K_M.gguf` — feed into `backend/Modelfile` → `ollama create nutrivision`.

Benefits: nutrition answers tuned to your JSON style, and a **working voice-log path** (audio is only in the fine-tune).

### Recommended plan for the hackathon
1. **Now:** demo with `gemma4:e4b`. Everything except audio works, fully offline. Ship this first.
2. **If time allows:** run the Colab fine-tune, export GGUF, `ollama create nutrivision`, and spin up the GPU audio backend. Then record the multimodal (photo **+** voice) demo for extra wow.

---

## Wiring audio remotely (optional, for Option 2)
If audio runs on a separate GPU host, the local backend can forward audio there instead of loading Unsloth locally. The seam is `agent.py`'s audio stage — swap the in-process `audio_backend.transcribe_meal(...)` call for an HTTP POST to the GPU host's `/api/agent` (audio-only). Small change; ask and I'll add the `NUTRIVISION_AUDIO_URL` env-var passthrough.

---

## Environment variables
| Var | Default | Used by |
| --- | --- | --- |
| `OLLAMA_HOST` | `http://localhost:11434` | vision + tools |
| `NUTRIVISION_MODEL` | `gemma4:e4b` | Ollama model tag |
| `NUTRIVISION_ADAPTER` | `nutrivision_adapter` | audio (Unsloth) |
| `NUTRIVISION_BASE` | `unsloth/gemma-4-E4B-it` | audio fallback |
