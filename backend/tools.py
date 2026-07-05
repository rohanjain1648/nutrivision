# ─────────────────────────────────────────────────────────────
#  NutriVision Agent — Tool Layer
#  These are the functions Gemma 4 calls autonomously via native
#  function calling. Each has an OpenAI/Ollama-style JSON schema
#  (TOOL_SCHEMAS) and a Python implementation (TOOL_IMPLS).
#
#  State (the daily journal + user goal) is persisted to a local
#  JSON file so the whole thing works offline with no database.
# ─────────────────────────────────────────────────────────────

from __future__ import annotations
import json
from datetime import date
from pathlib import Path

from nutrition_db import lookup_food, health_score, pretty_name

STATE_FILE = Path(__file__).parent / "journal_state.json"

DEFAULT_GOAL = {
    "daily_calories": 2000,
    "daily_protein": 100,
    "diet": "balanced",   # balanced | high_protein | low_carb | vegetarian | non_vegetarian
}


# ──────────────────────────────────────────────
#  Persistent state (offline, file-based)
# ──────────────────────────────────────────────

def _load_state() -> dict:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except json.JSONDecodeError:
            pass
    return {"goal": dict(DEFAULT_GOAL), "journal": {}}


def _save_state(state: dict) -> None:
    STATE_FILE.write_text(json.dumps(state, indent=2))


def _today() -> str:
    return date.today().isoformat()


def _today_entries(state: dict) -> list[dict]:
    return state["journal"].setdefault(_today(), [])


def reset_today() -> None:
    """Clears today's journal (used by the /reset endpoint for clean demos)."""
    state = _load_state()
    state["journal"][_today()] = []
    _save_state(state)


# ──────────────────────────────────────────────
#  Tool implementations
#  Each returns a JSON-serialisable dict that gets
#  fed back to the model as the tool result.
# ──────────────────────────────────────────────

# Conservative generic fallback for foods not in the local DB (e.g. raw
# ingredients like "zucchini" or "bell peppers" that aren't whole dishes).
# This keeps every number Gemma ever logs grounded in a TOOL result — never
# in the model's own guess — even when the exact food isn't catalogued.
GENERIC_ESTIMATE = {
    "calories": 35, "protein": 1.5, "carbs": 5.0, "fat": 1.0, "fiber": 1.5,
    "serving": "1 serving (estimated)",
}


def lookup_nutrition(food_name: str, servings: float = 1.0) -> dict:
    """
    Look up calories + macros for a food from the local DB, scaled by servings.
    If the exact food isn't catalogued, returns a conservative generic estimate
    instead of leaving the caller with no numbers — the estimate still comes
    from this tool, not from the model, so grounding holds either way.
    """
    key, data = lookup_food(food_name)
    s = max(0.1, float(servings))

    if data is None:
        e = GENERIC_ESTIMATE
        return {
            "found": False,
            "estimated": True,
            "food": food_name,
            "servings": s,
            "serving_size": e["serving"],
            "calories": round(e["calories"] * s),
            "protein_g": round(e["protein"] * s, 1),
            "carbs_g": round(e["carbs"] * s, 1),
            "fat_g": round(e["fat"] * s, 1),
            "fiber_g": round(e["fiber"] * s, 1),
            "health_score": 5,
            "message": f"'{food_name}' isn't in the local nutrition DB — using a generic estimate.",
        }

    return {
        "found": True,
        "estimated": False,
        "food": pretty_name(key),
        "servings": s,
        "serving_size": data["serving"],
        "calories": round(data["calories"] * s),
        "protein_g": round(data["protein"] * s, 1),
        "carbs_g": round(data["carbs"] * s, 1),
        "fat_g": round(data["fat"] * s, 1),
        "fiber_g": round(data["fiber"] * s, 1),
        "health_score": health_score(data),
    }


def log_meal(food_name: str, calories: float, protein_g: float = 0,
             carbs_g: float = 0, fat_g: float = 0, fiber_g: float = 0,
             servings: float = 1.0, estimated: bool = False) -> dict:
    """Add a food item to today's nutrition journal."""
    state = _load_state()
    entry = {
        "food": food_name,
        "servings": float(servings),
        "calories": round(float(calories)),
        "protein_g": round(float(protein_g), 1),
        "carbs_g": round(float(carbs_g), 1),
        "fat_g": round(float(fat_g), 1),
        "fiber_g": round(float(fiber_g), 1),
        "estimated": bool(estimated),
    }
    _today_entries(state).append(entry)
    _save_state(state)
    return {"logged": True, "entry": entry, "items_today": len(_today_entries(state))}


def get_daily_summary() -> dict:
    """Return today's running totals and remaining budget vs the user's goal."""
    state = _load_state()
    goal = state["goal"]
    entries = _today_entries(state)
    totals = {
        "calories": sum(e["calories"] for e in entries),
        "protein_g": round(sum(e["protein_g"] for e in entries), 1),
        "carbs_g": round(sum(e["carbs_g"] for e in entries), 1),
        "fat_g": round(sum(e["fat_g"] for e in entries), 1),
        "fiber_g": round(sum(e["fiber_g"] for e in entries), 1),
    }
    return {
        "date": _today(),
        "meals_logged": len(entries),
        "totals": totals,
        "goal": goal,
        "remaining_calories": goal["daily_calories"] - totals["calories"],
        "remaining_protein_g": round(goal["daily_protein"] - totals["protein_g"], 1),
        "entries": entries,
    }


def check_goal_progress() -> dict:
    """Assess how today's intake tracks against the user's calorie & protein goals."""
    summary = get_daily_summary()
    goal = summary["goal"]
    totals = summary["totals"]
    cal_pct = round(100 * totals["calories"] / max(1, goal["daily_calories"]))
    pro_pct = round(100 * totals["protein_g"] / max(1, goal["daily_protein"]))

    if cal_pct > 105:
        status = "over_calories"
    elif cal_pct >= 90:
        status = "on_track"
    elif cal_pct >= 40:
        status = "room_to_eat"
    else:
        status = "under_eating"

    return {
        "status": status,
        "calorie_pct_of_goal": cal_pct,
        "protein_pct_of_goal": pro_pct,
        "remaining_calories": summary["remaining_calories"],
        "remaining_protein_g": summary["remaining_protein_g"],
    }


def suggest_next_meal(remaining_calories: float = None, prefer_high_protein: bool = True,
                       veg_only: bool = None) -> dict:
    """Suggest foods from the local DB that fit the remaining calorie budget.

    veg_only=True restricts to vegetarian foods, veg_only=False restricts to NON-vegetarian
    foods (excludes veg items too — this is an exclusive filter, not just "no restriction").
    Defaults to the user's stored diet preference (set_user_goal(diet=...)) when not
    explicitly passed, so the frontend's Veg/Non-Veg toggle works without the model having
    to remember to pass this argument on every call.
    """
    from nutrition_db import FOOD_NUTRITION
    state = _load_state()
    if remaining_calories is None:
        remaining_calories = check_goal_progress()["remaining_calories"]
    if veg_only is None:
        diet = state["goal"].get("diet")
        if diet == "vegetarian":
            veg_only = True
        elif diet == "non_vegetarian":
            veg_only = False
        # else: diet is "balanced" or unset — no filter, veg_only stays None

    budget = max(0, float(remaining_calories))
    candidates = []
    for key, n in FOOD_NUTRITION.items():
        is_veg = n.get("veg", True)
        if veg_only is True and not is_veg:
            continue
        if veg_only is False and is_veg:
            continue
        if n["calories"] <= budget + 50:
            score = n["protein"] * (2 if prefer_high_protein else 1) + n["fiber"] * 1.5 - n["fat"] * 0.5
            candidates.append((score, key, n))
    candidates.sort(reverse=True)

    suggestions = [
        {
            "food": pretty_name(k),
            "calories": n["calories"],
            "protein_g": n["protein"],
            "serving": n["serving"],
            "veg": n.get("veg", True),
        }
        for _, k, n in candidates[:3]
    ]
    return {"remaining_calories": round(budget), "veg_only": veg_only, "suggestions": suggestions}


def set_user_goal(daily_calories: int = None, daily_protein: int = None, diet: str = None) -> dict:
    """Update the user's daily calorie / protein target and diet preference."""
    state = _load_state()
    if daily_calories is not None:
        state["goal"]["daily_calories"] = int(daily_calories)
    if daily_protein is not None:
        state["goal"]["daily_protein"] = int(daily_protein)
    if diet is not None:
        state["goal"]["diet"] = diet
    _save_state(state)
    return {"updated": True, "goal": state["goal"]}


# ──────────────────────────────────────────────
#  Tool registry
# ──────────────────────────────────────────────

TOOL_IMPLS = {
    "lookup_nutrition": lookup_nutrition,
    "log_meal": log_meal,
    "get_daily_summary": get_daily_summary,
    "check_goal_progress": check_goal_progress,
    "suggest_next_meal": suggest_next_meal,
    "set_user_goal": set_user_goal,
}

# JSON schemas Ollama passes to Gemma so it knows what it can call.
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "lookup_nutrition",
            "description": "Look up calories and macronutrients (protein, carbs, fat, fiber) for a food item from the local nutrition database, scaled by the number of servings. If the exact food isn't catalogued, this still returns a usable generic estimate (marked estimated=true) — never estimate the numbers yourself, always use exactly what this tool returns.",
            "parameters": {
                "type": "object",
                "properties": {
                    "food_name": {"type": "string", "description": "Name of the food, e.g. 'pizza', 'grilled salmon', 'dal'."},
                    "servings": {"type": "number", "description": "Number of servings/portions. Default 1."},
                },
                "required": ["food_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "log_meal",
            "description": "Add a food item with its calories and macros to today's nutrition journal. Always call lookup_nutrition first and pass its exact returned values here — never invent or adjust the numbers yourself.",
            "parameters": {
                "type": "object",
                "properties": {
                    "food_name": {"type": "string"},
                    "calories": {"type": "number"},
                    "protein_g": {"type": "number"},
                    "carbs_g": {"type": "number"},
                    "fat_g": {"type": "number"},
                    "fiber_g": {"type": "number"},
                    "servings": {"type": "number"},
                    "estimated": {"type": "boolean", "description": "Pass true if lookup_nutrition returned estimated=true for this food."},
                },
                "required": ["food_name", "calories"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_daily_summary",
            "description": "Get today's running totals (calories + macros), the user's goal, and remaining calorie/protein budget.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_goal_progress",
            "description": "Assess how today's intake compares to the user's calorie and protein goals. Returns a status like on_track, over_calories, or room_to_eat.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "suggest_next_meal",
            "description": "Suggest foods that fit within the user's remaining calorie budget for today. Use when the user asks what to eat next or has calories remaining.",
            "parameters": {
                "type": "object",
                "properties": {
                    "remaining_calories": {"type": "number", "description": "Calories left for the day. If omitted, computed from the journal."},
                    "prefer_high_protein": {"type": "boolean"},
                    "veg_only": {"type": "boolean", "description": "true restricts to vegetarian foods only, false restricts to NON-vegetarian foods only (excludes vegetarian items too). If omitted, defaults to the user's stored diet preference."},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_user_goal",
            "description": "Update the user's daily calorie target, daily protein target, and/or diet preference.",
            "parameters": {
                "type": "object",
                "properties": {
                    "daily_calories": {"type": "integer"},
                    "daily_protein": {"type": "integer"},
                    "diet": {"type": "string", "description": "balanced | high_protein | low_carb | vegetarian | non_vegetarian"},
                },
            },
        },
    },
]
