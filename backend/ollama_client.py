# ─────────────────────────────────────────────────────────────
#  NutriVision Agent — Ollama Client
#  Thin wrapper over Ollama's local HTTP API (default 11434).
#  Everything here runs on-device: no external network calls.
#
#  Ollama endpoints used:
#    POST /api/chat   — chat with tools + images (vision)
#    GET  /api/tags   — health / model availability check
# ─────────────────────────────────────────────────────────────

from __future__ import annotations
import os
import base64
import requests

OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
# The Gemma multimodal model tag served by Ollama. Point this at your
# fine-tuned GGUF (see Modelfile) or a stock Gemma multimodal build.
MODEL = os.environ.get("NUTRIVISION_MODEL", "gemma4:e4b")

# Gemma recommended sampling
DEFAULT_OPTIONS = {
    "temperature": 1.0,
    "top_p": 0.95,
    "top_k": 64,
    "num_ctx": 4096,
}


class OllamaError(RuntimeError):
    pass


def is_available() -> tuple[bool, str]:
    """Returns (ok, detail). Used by the /health endpoint."""
    try:
        r = requests.get(f"{OLLAMA_HOST}/api/tags", timeout=3)
        r.raise_for_status()
        tags = [m.get("name", "") for m in r.json().get("models", [])]
        has_model = any(MODEL.split(":")[0] in t for t in tags)
        detail = f"model '{MODEL}' present" if has_model else f"model '{MODEL}' NOT pulled (run: ollama pull {MODEL})"
        return True, detail
    except requests.RequestException as e:
        return False, f"Ollama not reachable at {OLLAMA_HOST} ({e}). Start it with: ollama serve"


def encode_image(image_bytes: bytes) -> str:
    """Base64-encode raw image bytes for Ollama's `images` field."""
    return base64.b64encode(image_bytes).decode("utf-8")


_supports_tools: bool | None = None


def supports_tools() -> bool:
    """
    Probe (once, cached) whether the current Ollama model accepts the native
    `tools` API. Stock gemma4 builds return 400 'does not support tools', in
    which case the agent falls back to a prompt-based protocol.
    """
    global _supports_tools
    if _supports_tools is not None:
        return _supports_tools
    try:
        r = requests.post(
            f"{OLLAMA_HOST}/api/chat",
            json={
                "model": MODEL,
                "messages": [{"role": "user", "content": "ping"}],
                "tools": [{"type": "function", "function": {
                    "name": "noop", "description": "probe",
                    "parameters": {"type": "object", "properties": {}}}}],
                "stream": False,
            },
            timeout=30,
        )
        _supports_tools = r.status_code != 400 or "does not support tools" not in r.text
    except requests.RequestException:
        _supports_tools = False
    return _supports_tools


def chat(messages: list[dict], tools: list[dict] | None = None,
         options: dict | None = None, timeout: int = 120) -> dict:
    """
    One turn of Ollama chat. Returns the `message` object, which may contain
    `content` (text) and/or `tool_calls` (list of function calls Gemma wants).
    """
    payload = {
        "model": MODEL,
        "messages": messages,
        "stream": False,
        "options": {**DEFAULT_OPTIONS, **(options or {})},
    }
    if tools:
        payload["tools"] = tools

    try:
        r = requests.post(f"{OLLAMA_HOST}/api/chat", json=payload, timeout=timeout)
        r.raise_for_status()
    except requests.RequestException as e:
        raise OllamaError(f"Ollama chat failed: {e}") from e

    data = r.json()
    if "message" not in data:
        raise OllamaError(f"Unexpected Ollama response: {data}")
    return data["message"]
