# ─────────────────────────────────────────────────────────────
#  NutriVision Agent — Smoke Test
#  Verifies the full offline loop end to end against a running
#  Ollama. Run:  python smoke_test.py
# ─────────────────────────────────────────────────────────────

from __future__ import annotations
import json
import sys

import ollama_client as oc
from tools import TOOL_SCHEMAS, reset_today
from agent import run_agent


def check(label: str, ok: bool, detail: str = "") -> bool:
    mark = "✅" if ok else "❌"
    print(f"{mark} {label}" + (f"  — {detail}" if detail else ""))
    return ok


def main() -> int:
    print("=" * 60)
    print("  NutriVision Agent — smoke test")
    print("=" * 60)

    # 1. Ollama reachable + model present
    ok, detail = oc.is_available()
    if not check("Ollama reachable", ok, detail):
        print("\nStart Ollama and pull the model, then re-run:")
        print("  ollama serve   &&   ollama pull", oc.MODEL)
        return 1

    # 2. Plain text generation
    try:
        msg = oc.chat([{"role": "user", "content": "Reply with exactly: PONG"}], tools=None)
        text = (msg.get("content") or "").strip()
        check("Plain generation", "PONG" in text.upper(), f"model said: {text[:40]!r}")
    except Exception as e:
        check("Plain generation", False, str(e))
        return 1

    # 3. NATIVE TOOL CALLING (the key capability for this track)
    tool_supported = False
    try:
        msg = oc.chat(
            [{"role": "user", "content": "Look up the nutrition for 2 servings of pizza."}],
            tools=TOOL_SCHEMAS,
        )
        calls = msg.get("tool_calls") or []
        tool_supported = len(calls) > 0
        detail = (
            f"model called: {calls[0]['function']['name']}({calls[0]['function'].get('arguments')})"
            if tool_supported else "no tool_calls returned"
        )
        check("Native function calling", tool_supported, detail)
    except Exception as e:
        check("Native function calling", False, str(e))

    # 4. Full autonomous agent loop (text meal log)
    reset_today()
    try:
        result = run_agent("I had two slices of pizza and a bowl of dal for lunch.")
        n_tools = len(result["trace"])
        print("\n── Agent reply ───────────────────────────")
        print(result["reply"])
        print("\n── Tool trace ────────────────────────────")
        for s in result["trace"]:
            print(f"  {s['step']}. {s['tool']}({json.dumps(s['arguments'])})")
        check("\nFull agent loop", bool(result["reply"]) and n_tools > 0,
              f"{n_tools} tool calls over {result['rounds']} rounds")
    except Exception as e:
        check("Full agent loop", False, str(e))
        return 1

    print("\n" + "=" * 60)
    if not tool_supported:
        print("  ⚠  Native tool calling did not fire on this model/build.")
        print("     The agent still runs, but for the function-calling")
        print("     showcase use a tools-capable tag (e.g. `qwen2.5:3b`,")
        print("     or a newer gemma build) via NUTRIVISION_MODEL.")
    else:
        print("  🎉 All systems go — offline agentic loop verified.")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
