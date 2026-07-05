# ─────────────────────────────────────────────────────────────
#  NutriVision Agent — Autonomous Agent Loop
#
#  This is the technical heart of the entry. It showcases Gemma 4's
#  NATIVE FUNCTION CALLING: the model is given a set of tools and
#  decides — on its own — which to call and in what order to fully
#  process a meal (identify -> look up -> log -> assess -> coach).
#
#  Pipeline:
#    1. VISION-TO-TEXT  (optional): if an image is provided, Gemma
#       first describes the plate and extracts a list of foods.
#    2. AGENT LOOP: Gemma is handed the food description + the tool
#       schemas and autonomously chains tool calls until it produces
#       a final natural-language coaching answer.
#
#  Every tool call is captured into a `trace` so the frontend can
#  render the agent's live reasoning.
#
#  GROUNDING GUARANTEE: if the loop ever exhausts its round budget
#  before the model volunteers a final answer, get_daily_summary and
#  check_goal_progress are force-executed (for real, via _execute_tool)
#  before asking for a final answer — so the model can never free-
#  narrate totals or goal-progress numbers it never actually computed.
# ─────────────────────────────────────────────────────────────

from __future__ import annotations
import json

import ollama_client as oc
from tools import TOOL_IMPLS, TOOL_SCHEMAS

MAX_TOOL_ROUNDS = 16

# Tools with a real side effect — never dedup-shortcut these, always execute.
NON_IDEMPOTENT_TOOLS = {"log_meal", "set_user_goal"}

SYSTEM_PROMPT = """You are NutriVision, an autonomous on-device nutrition coach powered by Gemma 4.
You have tools to look up nutrition, log meals to the user's daily journal, check goal progress, and suggest meals.

Behave like an agent, not a chatbot:
- When the user reports or shows food they ate, for EACH distinct dish: call lookup_nutrition, then log_meal
  using EXACTLY the numbers lookup_nutrition returned — never adjust or invent them yourself, even when
  lookup_nutrition marks a food "estimated" (that estimate is still the tool's number, not yours).
- After logging everything, call get_daily_summary and check_goal_progress to understand where they stand.
- If they are under budget or ask what to eat, call suggest_next_meal.
- Only stop calling tools once you have everything needed to coach the user.
- If a tool call fails or repeats a result you already have, do not retry it — move on.

Your FINAL message (no tool call) must be concise, warm, and specific: state what you logged,
the day's running totals vs their goal, and one actionable tip. Do not invent numbers —
always base them on tool results."""

VISION_PROMPT = """Look at this meal photo. Identify the distinct DISH(ES) a person would actually log as
separate meal items — for example "veggie pizza" or "caesar salad" — NOT individual ingredients, toppings,
garnishes, or condiments (do not list crust, individual vegetables, or sauces as separate items). Estimate
the serving count for each dish. Respond with ONLY a short line per dish in the form:
`<dish name> — <servings> serving(s)`. No extra commentary."""


def describe_image(image_bytes: bytes) -> str:
    """Stage 1: vision-to-text. Gemma turns the plate photo into a food list."""
    msg = {
        "role": "user",
        "content": VISION_PROMPT,
        "images": [oc.encode_image(image_bytes)],
    }
    result = oc.chat([msg], tools=None)
    return (result.get("content") or "").strip()


def run_agent(user_text: str, image_bytes: bytes | None = None,
              audio_bytes: bytes | None = None, audio_suffix: str = ".wav") -> dict:
    """
    Runs the full autonomous pipeline. Returns:
      {
        "reply": str,              # final coaching message
        "vision": str | None,      # food list extracted from the image
        "audio": str | None,       # food list extracted from the voice log
        "trace": [ {step, tool, arguments, result}, ... ],
        "rounds": int,
        "truncated": bool,         # True if the round budget was exhausted
      }
    """
    trace: list[dict] = []
    vision_text = None
    audio_text = None

    perceived: list[str] = []
    user_content = user_text.strip()

    # Make the user's stored diet preference an explicit constraint, not just
    # something suggest_next_meal filters on silently — otherwise Gemma's own
    # free-text coaching "tip" can still recommend meat/fish to a vegetarian
    # even when it never calls the tool at all.
    from tools import get_daily_summary
    diet = get_daily_summary()["goal"].get("diet", "balanced")
    if diet == "vegetarian":
        perceived.append(
            "The user's diet preference is VEGETARIAN. Only ever suggest vegetarian foods "
            "(no meat, poultry, or fish) — whether via suggest_next_meal or in your own coaching tip."
        )
    elif diet == "non_vegetarian":
        perceived.append(
            "The user's diet preference is NON-VEGETARIAN. Only ever suggest non-vegetarian foods "
            "(meat, poultry, or fish) — whether via suggest_next_meal or in your own coaching tip. "
            "Do not suggest purely vegetarian dishes like dal or salad as the tip."
        )

    # ── Stage 1a: vision-to-text (via Ollama) ──
    if image_bytes is not None:
        vision_text = describe_image(image_bytes)
        trace.append({"step": len(trace) + 1, "tool": "vision", "arguments": {},
                      "result": vision_text})
        perceived.append(f"From the photo I saw:\n{vision_text}")

    # ── Stage 1b: audio-to-text (via Unsloth) ──
    if audio_bytes is not None:
        import audio_backend
        try:
            audio_text = audio_backend.transcribe_meal(audio_bytes, suffix=audio_suffix)
        except Exception as e:
            audio_text = f"(audio unavailable: {e})"
        trace.append({"step": len(trace) + 1, "tool": "audio", "arguments": {},
                      "result": audio_text})
        perceived.append(f"From the voice log I heard:\n{audio_text}")

    # Fold any perceived modalities into the user turn.
    if perceived:
        prefix = "\n\n".join(perceived) + "\n\n"
        user_content = prefix + (user_content or "Log this meal and tell me how I'm doing today.")

    # ── Stage 2: autonomous tool-calling loop ──
    # Use Ollama's native tools API when the model supports it; otherwise fall
    # back to a prompt-based JSON protocol that works on ANY Gemma build.
    native = oc.supports_tools()
    if native:
        reply, rounds, truncated = _native_loop(user_content, trace)
    else:
        reply, rounds, truncated = _prompted_loop(user_content, trace)

    return {
        "reply": reply,
        "vision": vision_text,
        "audio": audio_text,
        "trace": trace,
        "rounds": rounds,
        "mode": "native" if native else "prompted",
        "truncated": truncated,
    }


# ──────────────────────────────────────────────
#  Tool execution (shared by both loops)
# ──────────────────────────────────────────────

def _args_key(args: dict) -> str:
    return json.dumps(args, sort_keys=True, default=str)


def _find_repeat(name: str, args: dict, trace: list[dict]) -> dict | None:
    """Look for a prior call to the same tool with identical arguments this turn."""
    key = _args_key(args)
    for entry in trace:
        if entry["tool"] == name and _args_key(entry["arguments"]) == key:
            return entry["result"]
    return None


def _execute_tool(name: str, args: dict, trace: list[dict]) -> dict:
    # Read-only/idempotent tools: short-circuit exact repeats instead of
    # burning a round on a call that will just return the same thing again.
    if name not in NON_IDEMPOTENT_TOOLS:
        prior = _find_repeat(name, args, trace)
        if prior is not None:
            result = {
                **prior,
                "note": "You already called this exact action — reusing the prior result. Try a different action instead of repeating this one.",
            }
            trace.append({"step": len(trace) + 1, "tool": name, "arguments": args, "result": result})
            return result

    impl = TOOL_IMPLS.get(name)
    if impl is None:
        result = {"error": f"unknown tool '{name}'"}
    else:
        try:
            result = impl(**args)
        except TypeError as e:
            result = {"error": f"bad arguments for {name}: {e}"}
        except Exception as e:  # keep the loop crash-proof
            result = {"error": f"{name} failed: {e}"}
    trace.append({"step": len(trace) + 1, "tool": name, "arguments": args, "result": result})
    return result


def _force_ground_totals(trace: list[dict]) -> tuple[dict, dict]:
    """
    Executes get_daily_summary and check_goal_progress FOR REAL (via
    _execute_tool, so they land in the trace) regardless of whether the
    model called them itself. Used right before any "give a final answer"
    fallback, so the model is never left to narrate totals/goal numbers
    it never actually computed.
    """
    summary = _execute_tool("get_daily_summary", {}, trace)
    progress = _execute_tool("check_goal_progress", {}, trace)
    return summary, progress


# ──────────────────────────────────────────────
#  Native tools loop (Ollama `tools` API)
# ──────────────────────────────────────────────

def _native_loop(user_content: str, trace: list[dict]) -> tuple[str, int, bool]:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]
    rounds = 0
    for rounds in range(1, MAX_TOOL_ROUNDS + 1):
        message = oc.chat(messages, tools=TOOL_SCHEMAS)
        messages.append(message)
        tool_calls = message.get("tool_calls") or []
        if not tool_calls:
            return (message.get("content") or "").strip(), rounds, False
        for call in tool_calls:
            fn = call.get("function", {})
            name = fn.get("name", "")
            args = fn.get("arguments", {}) or {}
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except json.JSONDecodeError:
                    args = {}
            result = _execute_tool(name, args, trace)
            messages.append({"role": "tool", "name": name, "content": json.dumps(result)})

    # Round budget exhausted — force real grounding before the final answer.
    summary, progress = _force_ground_totals(trace)
    messages.append({"role": "tool", "name": "get_daily_summary", "content": json.dumps(summary)})
    messages.append({"role": "tool", "name": "check_goal_progress", "content": json.dumps(progress)})
    messages.append({"role": "user",
                     "content": "Summarise now with a final answer, using exactly the totals and goal "
                                "progress above. Do not call any more tools."})
    final = oc.chat(messages, tools=None)
    return (final.get("content") or "").strip(), rounds, True


# ──────────────────────────────────────────────
#  Prompt-based tools loop (model-agnostic fallback)
#  Works with stock gemma4 in Ollama, which rejects the native
#  tools API. The model emits one JSON action per turn; we parse,
#  execute, and feed the result back until it returns a final answer.
# ──────────────────────────────────────────────

def _tools_doc() -> str:
    lines = []
    for t in TOOL_SCHEMAS:
        f = t["function"]
        params = ", ".join(f.get("parameters", {}).get("properties", {}).keys()) or "—"
        lines.append(f"- {f['name']}({params}): {f['description']}")
    return "\n".join(lines)


PROMPTED_SYSTEM = SYSTEM_PROMPT + f"""

You do NOT have a native tool API. Instead, use tools by emitting JSON.
AVAILABLE TOOLS:
{_tools_doc()}

PROTOCOL — every message you send must be a SINGLE JSON object, nothing else:
  To call a tool:   {{"tool": "<name>", "arguments": {{ ... }}}}
  To finish:        {{"final": "<your concise coaching message>"}}
Call ONE tool per message. After each tool call I will reply with the tool's
result, then you decide the next action. Base all numbers on tool results."""


def _extract_json(text: str) -> dict | None:
    text = text.strip()
    if "```" in text:  # strip code fences
        parts = text.split("```")
        for p in parts:
            p = p.strip()
            if p.startswith("json"):
                p = p[4:].strip()
            if p.startswith("{"):
                text = p
                break
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end < start:
        return None
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None


def _prompted_loop(user_content: str, trace: list[dict]) -> tuple[str, int, bool]:
    messages = [
        {"role": "system", "content": PROMPTED_SYSTEM},
        {"role": "user", "content": user_content},
    ]
    rounds = 0
    for rounds in range(1, MAX_TOOL_ROUNDS + 1):
        message = oc.chat(messages)
        content = (message.get("content") or "").strip()
        messages.append({"role": "assistant", "content": content})

        action = _extract_json(content)
        if action is None:
            return content, rounds, False  # not JSON — treat as final prose answer
        if "final" in action:
            return str(action["final"]).strip(), rounds, False
        if "tool" in action:
            name = action.get("tool", "")
            args = action.get("arguments", {}) or {}
            if not isinstance(args, dict):
                args = {}
            result = _execute_tool(name, args, trace)
            messages.append({"role": "user",
                             "content": f"TOOL RESULT for {name}: {json.dumps(result)}"})
        else:
            return content, rounds, False

    # Round budget exhausted — force real grounding before the final answer.
    summary, progress = _force_ground_totals(trace)
    messages.append({"role": "user", "content": (
        f"TOOL RESULT for get_daily_summary: {json.dumps(summary)}\n"
        f"TOOL RESULT for check_goal_progress: {json.dumps(progress)}\n"
        'Reply now with ONLY {"final": "..."} summarising the meal and the day, '
        "using exactly the totals and goal progress above."
    )})
    final = oc.chat(messages)
    action = _extract_json((final.get("content") or ""))
    if action and "final" in action:
        return str(action["final"]).strip(), rounds, True
    return (final.get("content") or "").strip(), rounds, True
