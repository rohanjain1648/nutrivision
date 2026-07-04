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
    "diet": "balanced",   # balanced | high_protein | low_carb | vegetarian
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

def lookup_nutrition(food_name: str, servings: float = 1.0) -> dict:
    """Look up calories + macros for a food from the local DB, scaled by servings."""
    key, data = lookup_food(food_name)
    if data is None:
        return {
            "found": False,
            "food": food_name,
            "message": f"'{food_name}' not in the local nutrition DB. Estimate from a similar food.",
        }
    s = max(0.1, float(servings))
    return {
        "found": True,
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
             servings: float = 1.0) -> dict:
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


def suggest_next_meal(remaining_calories: float = None, prefer_high_protein: bool = True) -> dict:
    """Suggest foods from the local DB that fit the remaining calorie budget."""
    from nutrition_db import FOOD_NUTRITION
    if remaining_calories is None:
        remaining_calories = check_goal_progress()["remaining_calories"]

    budget = max(0, float(remaining_calories))
    candidates = []
    for key, n in FOOD_NUTRITION.items():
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
        }
        for _, k, n in candidates[:3]
    ]
    return {"remaining_calories": round(budget), "suggestions": suggestions}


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
            "description": "Look up calories and macronutrients (protein, carbs, fat, fiber) for a food item from the local nutrition database, scaled by the number of servings.",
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
            "description": "Add a food item with its calories and macros to today's nutrition journal. Call this after looking up nutrition for each food the user actually ate.",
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
                    "diet": {"type": "string", "description": "balanced | high_protein | low_carb | vegetarian"},
                },
            },
        },
    },
]
