"""Claude chooses the week's meals (US6), only from recipes that already passed the filters.

Claude gets recipe ids with facts calculated in code, and three of the user's answers
(meals, eating style, liked foods). It never gets a name, an email, a neighbourhood, body data,
allergies or the kashrut answer. Its reply is a list of ids: planner.weekly_plan checks each
one and fills the rest, so a missing key, an error or a bad reply only means the code chooses.
"""
from __future__ import annotations

import json
import logging
import os
from typing import Dict, List, Mapping, NamedTuple, Optional

import anthropic

from manager.catalogue import Ingredient
from manager.planner import DAYS, MAX_PROTEINS, allowed_recipes, slot
from manager.profile import MEALS, Profile
from manager.recipes import Recipe, nutrition

MODEL = "claude-haiku-5-5"  # the product specification asks for a small model
TIMEOUT = 20  # seconds, for each of two attempts; then the code chooses
MAX_TOKENS = 8000  # room for thinking; the reply itself is under 1,000
USD_PER_MILLION = {"input": 0.10, "output": 0.50}  # MODEL's price, checked 2026-12-27

SYSTEM = f"""You plan one week of meals for a student in Jerusalem with a tight budget.

You get the meals to plan, the student's preferences and a list of recipes. Every recipe in the \
list is suitable for the student. Choose one recipe for each requested meal of each day.

Rules:
- Use only ids from the list, and only for a meal named in that recipe's "meals".
- Never use the same recipe twice in the week while other recipes are left for that meal.
- Cook the lunches and dinners of the week from at most {MAX_PROTEINS} different proteins (chicken, beef, \
fish, eggs, tofu, beans, chickpeas, cheese) and let them take turns.
- Never plan the same base (pasta or noodles, rice, bread or pita or tortilla) for the same meal on two \
days in a row, or twice on one day, while there is another choice.

What makes a good week, most important first:
1. It is cheap: whole packages are bought, so prefer recipes that share ingredients, and prefer a \
lower cost_per_serving.
2. It includes foods the student likes.
3. It fits the eating style: "healthy" means more vegetables, legumes and protein; "relaxed" means \
quick and familiar food."""

SCHEMA = {
    "type": "object",
    "properties": {
        "week": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "day": {"type": "string", "enum": list(DAYS)},
                    "meal": {"type": "string", "enum": list(MEALS)},
                    "recipe_id": {"type": "string"},
                },
                "required": ["day", "meal", "recipe_id"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["week"],
    "additionalProperties": False,
}

log = logging.getLogger("uvicorn.error")  # the server's own log


class Answer(NamedTuple):
    choices: Dict[str, str]  # planner.slot(day, meal) -> recipe id, not checked yet
    input_tokens: int = 0
    output_tokens: int = 0

    @property
    def usd(self) -> float:
        return (self.input_tokens * USD_PER_MILLION["input"]
                + self.output_tokens * USD_PER_MILLION["output"]) / 1_000_000


NO_ANSWER = Answer({})


def request_text(recipes: List[Recipe], catalogue: Dict[str, Ingredient], profile: Profile,
                 costs: Mapping[str, Optional[float]]) -> str:
    """Everything Claude is told about this user.

    Last week's recipes are left out of a meal that has enough others, so Claude is not told about
    them; where there are too few, the planner decides which of them come back.
    """
    allowed = allowed_recipes(recipes, catalogue, profile)
    avoided = profile.avoided()
    others = {m: sum(m in r.meals and r.id not in avoided for r in allowed) for m in MEALS}
    enough = {m for m in MEALS if others[m] >= len(DAYS)}
    listed = []
    for recipe in allowed:
        meals = [m for m in recipe.meals if m in profile.meals
                 and not (recipe.id in avoided and m in enough)]
        if not meals:
            continue
        facts = nutrition(recipe.ingredients, catalogue)
        listed.append({
            "id": recipe.id, "name": recipe.name, "meals": meals, "minutes": recipe.minutes,
            "ingredients": [i for i in recipe.ingredients if not catalogue[i].pantry_staple],
            "kcal": round(facts.kcal), "protein_g": round(facts.protein),
            "cost_per_serving": costs.get(recipe.id),
        })
    return json.dumps({
        "days": DAYS,
        "meals_to_plan": [m for m in MEALS if m in profile.meals],
        "eating_style": profile.style,
        "liked_ingredients": profile.liked,
        "recipes": listed,
    }, ensure_ascii=False)


def ask(recipes: List[Recipe], catalogue: Dict[str, Ingredient], profile: Profile,
        costs: Mapping[str, Optional[float]]) -> Answer:
    """Claude's choices, or NO_ANSWER. Never raises: the code planner is the backup."""
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not key:
        return NO_ANSWER
    try:
        with anthropic.Anthropic(api_key=key, timeout=TIMEOUT, max_retries=1) as client:
            response = client.messages.create(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                system=SYSTEM,
                output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
                messages=[{"role": "user", "content": request_text(recipes, catalogue, profile, costs)}],
            )
        if response.stop_reason != "end_turn":
            raise ValueError(f"stopped with {response.stop_reason}")
        text = next((b.text for b in reversed(response.content) if b.type == "text"), "")
        choices = {slot(m["day"], m["meal"]): m["recipe_id"] for m in json.loads(text)["week"]}
    except anthropic.APIStatusError as error:  # the message can repeat the request, so only the code
        log.warning("Claude planner: HTTP %s, the code chooses", error.status_code)
    except anthropic.APIConnectionError as error:
        log.warning("Claude planner: %s, the code chooses", type(error).__name__)
    except (anthropic.AnthropicError, ValueError, KeyError, TypeError) as error:
        log.warning("Claude planner: unusable reply (%s), the code chooses", type(error).__name__)
    else:
        answer = Answer(choices, response.usage.input_tokens, response.usage.output_tokens)
        log.info("Claude planner: %d meals, %d input and %d output tokens, $%.5f",
                 len(choices), answer.input_tokens, answer.output_tokens, answer.usd)
        return answer
    return NO_ANSWER
