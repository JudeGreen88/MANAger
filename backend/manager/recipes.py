"""Test recipes: loading, validation and nutrition per serving.

Quantities are per serving, in the ingredient's package unit. Nutrition is
computed here from the catalogue (rule 3), never written into a recipe.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, NamedTuple, Tuple

from manager.catalogue import Ingredient, unmatched_ids
from manager.filters import Restrictions, recipe_violations
from manager.profile import MEALS

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "recipes.json"
MAX_MINUTES = 30
MAX_INGREDIENTS = 8
UNIT_GRAMS = {"eggs": 50}  # working assumption for ingredients counted in units


class RecipeError(ValueError):
    pass


@dataclass(frozen=True)
class Recipe:
    id: str
    name: str
    meals: Tuple[str, ...]
    minutes: int
    ingredients: Dict[str, float]
    steps: str
    is_test_data: bool
    name_he: str = ""
    steps_he: str = ""


class Nutrition(NamedTuple):
    kcal: float
    protein: float
    carbs: float
    fat: float


def _check(recipe: Recipe, catalogue: Dict[str, Ingredient]) -> None:
    ids = list(recipe.ingredients)
    problem = None
    if unmatched_ids(ids, catalogue):
        problem = f"unknown ingredients {unmatched_ids(ids, catalogue)}"
    elif not 0 < len(ids) <= MAX_INGREDIENTS:
        problem = "needs 1 to 8 ingredients"
    elif not 0 < recipe.minutes <= MAX_MINUTES:
        problem = "takes more than 30 minutes"
    elif not recipe.meals or set(recipe.meals) - set(MEALS):
        problem = "bad meal type"
    elif any(q <= 0 for q in recipe.ingredients.values()):
        problem = "quantities must be above 0"
    elif any(catalogue[i].package_unit == "unit" and i not in UNIT_GRAMS for i in ids):
        problem = "a unit ingredient has no weight in UNIT_GRAMS"
    elif recipe_violations(ids, catalogue, Restrictions(kosher=True)):
        problem = "is not kosher"
    if problem:
        raise RecipeError(f"{recipe.id}: {problem}")


def load_recipes(catalogue: Dict[str, Ingredient], path: Path = DEFAULT_PATH) -> List[Recipe]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    recipes = [
        Recipe(**{**r, "meals": tuple(r["meals"])}, is_test_data=data["is_test_data"])
        for r in data["recipes"]
    ]
    for recipe in recipes:
        _check(recipe, catalogue)
    if len({r.id for r in recipes}) != len(recipes):
        raise RecipeError("duplicate recipe id")
    return recipes


def nutrition(quantities: Dict[str, float], catalogue: Dict[str, Ingredient]) -> Nutrition:
    """Of one serving's quantities. Millilitres are counted as grams (approximation)."""
    total = [0.0, 0.0, 0.0, 0.0]
    for ingredient_id, quantity in quantities.items():
        i = catalogue[ingredient_id]
        grams = quantity * UNIT_GRAMS[i.id] if i.package_unit == "unit" else quantity
        for n, per_100 in enumerate((i.kcal_100g, i.protein_100g, i.carbs_100g, i.fat_100g)):
            total[n] += per_100 * grams / 100
    return Nutrition(*total)
