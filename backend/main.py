# ─────────────────────────────────────────────────────────────
#  NutriVision Agent — FastAPI Backend
#  Bridges the React frontend to the offline Gemma agent (Ollama).
#
#  Run:
#    pip install -r requirements.txt
#    uvicorn main:app --reload --port 8000
# ─────────────────────────────────────────────────────────────

from __future__ import annotations

from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import ollama_client as oc
from agent import run_agent
from tools import get_daily_summary, set_user_goal, reset_today

app = FastAPI(title="NutriVision Agent", version="1.0.0")

# Vite dev server + any local origin (offline demo).
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    ok, detail = oc.is_available()
    import audio_backend
    audio_ok, audio_detail = audio_backend.is_available()
    return {
        "ollama_ok": ok, "model": oc.MODEL, "detail": detail,
        "audio_ok": audio_ok, "audio_detail": audio_detail,
    }


@app.post("/api/agent")
async def agent_endpoint(
    text: str = Form(default=""),
    image: UploadFile | None = File(default=None),
    audio: UploadFile | None = File(default=None),
):
    """
    Main entry point. Accepts a text message and/or a meal photo and/or a voice log.
    Returns the agent's coaching reply plus the full tool-call trace.
    """
    image_bytes = await image.read() if image is not None else None
    audio_bytes = await audio.read() if audio is not None else None
    audio_suffix = ("." + audio.filename.rsplit(".", 1)[-1]) if (audio and "." in audio.filename) else ".wav"
    try:
        result = run_agent(text, image_bytes, audio_bytes, audio_suffix)
    except oc.OllamaError as e:
        return {"error": str(e), "reply": "", "trace": [], "vision": None, "audio": None, "rounds": 0, "truncated": False}
    # Attach the fresh daily summary so the dashboard updates in one round-trip.
    result["summary"] = get_daily_summary()
    return result


@app.get("/api/summary")
def summary():
    return get_daily_summary()


class GoalUpdate(BaseModel):
    daily_calories: int | None = None
    daily_protein: int | None = None
    diet: str | None = None


@app.post("/api/goal")
def update_goal(goal: GoalUpdate):
    return set_user_goal(goal.daily_calories, goal.daily_protein, goal.diet)


@app.post("/api/reset")
def reset():
    reset_today()
    return {"reset": True, "summary": get_daily_summary()}
