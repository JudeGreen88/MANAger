"""Scale each serving towards the user's daily calorie estimate."""
from __future__ import annotations

from typing import Dict

from manager.catalogue import Ingredient
from manager.recipes import Recipe, nutrition

# Share of the day's calories per meal (working assumption).
MEAL_SHARE = {"breakfast": 0.25, "lunch": 0.40, "dinner": 0.35}
MIN_FACTOR, MAX_FACTOR = 0.5, 2.5


def portion(recipe: Recipe, meal: str, daily_kcal: int,
            catalogue: Dict[str, Ingredient]) -> Dict[str, float]:
    """Quantities for one person: grams to the nearest 5, whole units, salt and spices as is."""
    factor = daily_kcal * MEAL_SHARE[meal] / nutrition(recipe.ingredients, catalogue).kcal
    factor = min(MAX_FACTOR, max(MIN_FACTOR, factor))
    scaled = {}
    for ingredient_id, quantity in recipe.ingredients.items():
        item = catalogue[ingredient_id]
        if item.pantry_staple and item.package_unit == "g":  # salt, spices
            scaled[ingredient_id] = quantity
        elif item.package_unit == "unit":
            scaled[ingredient_id] = max(1, round(quantity * factor))
        else:
            scaled[ingredient_id] = max(5, 5 * round(quantity * factor / 5))
    return scaled
