# ─────────────────────────────────────────────────────────────
#  NutriVision Agent — Local Nutrition Knowledge Base
#  Runs 100% offline. No cloud calls. This is the ground-truth
#  database the Gemma agent queries via the `lookup_nutrition` tool.
# ─────────────────────────────────────────────────────────────

from __future__ import annotations
import difflib

# Approximate values per the listed serving. `veg` marks whether the default
# preparation is vegetarian (no meat, fish, or eggs) — used to filter suggestions.
FOOD_NUTRITION: dict[str, dict] = {
    "pizza":          {"calories": 266, "protein": 11, "carbs": 33, "fat": 10, "fiber": 2, "serving": "1 slice (107g)", "veg": True},
    "salad":          {"calories": 20,  "protein": 2,  "carbs": 3,  "fat": 0,  "fiber": 2, "serving": "1 bowl (150g)", "veg": True},
    "sushi":          {"calories": 170, "protein": 9,  "carbs": 24, "fat": 4,  "fiber": 1, "serving": "6 pieces (156g)", "veg": False},
    "burger":         {"calories": 295, "protein": 17, "carbs": 24, "fat": 14, "fiber": 1, "serving": "1 burger (226g)", "veg": False},
    "pasta":          {"calories": 220, "protein": 8,  "carbs": 43, "fat": 2,  "fiber": 2, "serving": "1 cup (250g)", "veg": True},
    "steak":          {"calories": 271, "protein": 26, "carbs": 0,  "fat": 18, "fiber": 0, "serving": "1 serving (100g)", "veg": False},
    "ice_cream":      {"calories": 207, "protein": 4,  "carbs": 24, "fat": 11, "fiber": 0, "serving": "1 scoop (100g)", "veg": True},
    "omelette":       {"calories": 154, "protein": 11, "carbs": 1,  "fat": 12, "fiber": 0, "serving": "1 omelette (120g)", "veg": False},
    "waffles":        {"calories": 291, "protein": 8,  "carbs": 37, "fat": 13, "fiber": 1, "serving": "2 waffles (130g)", "veg": True},
    "fried_rice":     {"calories": 238, "protein": 5,  "carbs": 46, "fat": 3,  "fiber": 1, "serving": "1 cup (200g)", "veg": True},
    "hot_dog":        {"calories": 290, "protein": 11, "carbs": 23, "fat": 17, "fiber": 1, "serving": "1 hot dog (160g)", "veg": False},
    "apple_pie":      {"calories": 296, "protein": 2,  "carbs": 42, "fat": 14, "fiber": 2, "serving": "1 slice (125g)", "veg": True},
    "spring_rolls":   {"calories": 154, "protein": 5,  "carbs": 21, "fat": 5,  "fiber": 2, "serving": "2 rolls (100g)", "veg": True},
    "miso_soup":      {"calories": 40,  "protein": 3,  "carbs": 5,  "fat": 1,  "fiber": 1, "serving": "1 bowl (250ml)", "veg": True},
    "ramen":          {"calories": 436, "protein": 21, "carbs": 64, "fat": 10, "fiber": 2, "serving": "1 bowl (500ml)", "veg": False},
    "caesar_salad":   {"calories": 190, "protein": 7,  "carbs": 8,  "fat": 16, "fiber": 2, "serving": "1 serving (170g)", "veg": False},
    "chocolate_cake": {"calories": 352, "protein": 5,  "carbs": 51, "fat": 15, "fiber": 2, "serving": "1 slice (100g)", "veg": True},
    "pancakes":       {"calories": 227, "protein": 6,  "carbs": 28, "fat": 10, "fiber": 1, "serving": "2 pancakes (100g)", "veg": True},
    "grilled_salmon": {"calories": 206, "protein": 30, "carbs": 0,  "fat": 9,  "fiber": 0, "serving": "1 fillet (178g)", "veg": False},
    "chicken_wings":  {"calories": 290, "protein": 27, "carbs": 8,  "fat": 16, "fiber": 0, "serving": "4 wings (100g)", "veg": False},
    "dal":            {"calories": 116, "protein": 9,  "carbs": 20, "fat": 0,  "fiber": 5, "serving": "1 cup (200g)", "veg": True},
    "chapati":        {"calories": 104, "protein": 3,  "carbs": 18, "fat": 3,  "fiber": 2, "serving": "1 roti (40g)", "veg": True},
    "biryani":        {"calories": 290, "protein": 12, "carbs": 45, "fat": 7,  "fiber": 2, "serving": "1 cup (200g)", "veg": False},
    "idli":           {"calories": 58,  "protein": 2,  "carbs": 12, "fat": 0,  "fiber": 1, "serving": "2 idlis (80g)", "veg": True},
    "dosa":           {"calories": 133, "protein": 3,  "carbs": 24, "fat": 4,  "fiber": 1, "serving": "1 dosa (80g)", "veg": True},
    "rice":           {"calories": 205, "protein": 4,  "carbs": 45, "fat": 0,  "fiber": 1, "serving": "1 cup (158g)", "veg": True},
    "eggs":           {"calories": 78,  "protein": 6,  "carbs": 1,  "fat": 5,  "fiber": 0, "serving": "1 egg (50g)", "veg": False},
    "banana":         {"calories": 105, "protein": 1,  "carbs": 27, "fat": 0,  "fiber": 3, "serving": "1 medium (118g)", "veg": True},
    "apple":          {"calories": 95,  "protein": 0,  "carbs": 25, "fat": 0,  "fiber": 4, "serving": "1 medium (182g)", "veg": True},
    "yogurt":         {"calories": 149, "protein": 8,  "carbs": 11, "fat": 8,  "fiber": 0, "serving": "1 cup (245g)", "veg": True},
    "oatmeal":        {"calories": 158, "protein": 6,  "carbs": 27, "fat": 3,  "fiber": 4, "serving": "1 cup (234g)", "veg": True},
    "grilled_chicken":{"calories": 165, "protein": 31, "carbs": 0,  "fat": 4,  "fiber": 0, "serving": "1 breast (100g)", "veg": False},
}

# Common aliases → canonical keys so the agent's food names resolve well.
ALIASES = {
    "hamburger": "burger",
    "cheeseburger": "burger",
    "spaghetti": "pasta",
    "spaghetti_carbonara": "pasta",
    "noodles": "ramen",
    "salmon": "grilled_salmon",
    "chicken": "grilled_chicken",
    "chicken_breast": "grilled_chicken",
    "egg": "eggs",
    "roti": "chapati",
    "curd": "yogurt",
}


def _normalise(name: str) -> str:
    return name.strip().lower().replace(" ", "_").replace("-", "_")


def lookup_food(food_name: str) -> tuple[str, dict] | tuple[None, None]:
    """
    Resolves a free-text food name to a canonical entry.
    Uses exact match → alias → fuzzy match. Returns (canonical_key, data).
    """
    key = _normalise(food_name)

    if key in FOOD_NUTRITION:
        return key, FOOD_NUTRITION[key]
    if key in ALIASES:
        canon = ALIASES[key]
        return canon, FOOD_NUTRITION[canon]

    # substring match (e.g. "veg biryani" -> "biryani")
    for canon in FOOD_NUTRITION:
        if canon in key or key in canon:
            return canon, FOOD_NUTRITION[canon]

    # fuzzy fallback
    candidates = list(FOOD_NUTRITION.keys()) + list(ALIASES.keys())
    match = difflib.get_close_matches(key, candidates, n=1, cutoff=0.6)
    if match:
        m = match[0]
        canon = ALIASES.get(m, m)
        return canon, FOOD_NUTRITION[canon]

    return None, None


def health_score(n: dict) -> int:
    """Heuristic 1-10 score. Higher protein/fiber good; high fat/calories penalised."""
    raw = 10 - (n["fat"] * 0.2) + (n["protein"] * 0.3) - (n["calories"] * 0.005) + (n["fiber"] * 0.5)
    return max(1, min(10, round(raw)))


def pretty_name(key: str) -> str:
    return key.replace("_", " ").title()
