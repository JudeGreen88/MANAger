"""A week of meals chosen by code from the test recipes.

A stand-in for the AI step: the same filtering applies first, so whatever
picks the recipes only ever sees allowed ones.
"""
from __future__ import annotations

from collections import Counter
from typing import Dict, List, Optional, Set

from manager.catalogue import Ingredient
from manager.filters import recipe_violations
from manager.profile import MEALS, Profile
from manager.recipes import Recipe

DAYS = ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday")
MAX_REPEATS = 2  # per week, while other recipes are left
LIKED_WEIGHT = 3  # enough for a liked food with one recipe to be planned

Week = List[Dict[str, Optional[Recipe]]]


def allowed_recipes(recipes: List[Recipe], catalogue: Dict[str, Ingredient],
                    profile: Profile) -> List[Recipe]:
    """Recipes with no restriction conflict and no disliked ingredient."""
    restrictions = profile.restrictions()
    return [
        r for r in recipes
        if not recipe_violations(list(r.ingredients), catalogue, restrictions)
        and not set(r.ingredients) & set(profile.disliked)
    ]


def _score(recipe: Recipe, buying: Set[str], catalogue: Dict[str, Ingredient], profile: Profile) -> int:
    """Lower is better: ingredients not bought yet, less the liked ones."""
    new = {i for i in recipe.ingredients if not catalogue[i].pantry_staple} - buying
    return len(new) - LIKED_WEIGHT * len(set(recipe.ingredients) & set(profile.liked))


def weekly_plan(recipes: List[Recipe], catalogue: Dict[str, Ingredient], profile: Profile) -> Week:
    """Seven days of {meal: recipe}; None where no recipe fits.

    To keep the basket small, prefers recipes that need few ingredients not already
    in the week's list; a liked ingredient makes up for LIKED_WEIGHT new ones. A recipe is used a
    third time only when every other option has been used twice.
    """
    allowed = allowed_recipes(recipes, catalogue, profile)
    used: Counter = Counter()
    buying: set = set()

    week = []
    for _ in DAYS:
        day: Dict[str, Optional[Recipe]] = {}
        today: set = set()
        for meal in (m for m in MEALS if m in profile.meals):
            options = [r for r in allowed if meal in r.meals]
            choice = min(options, default=None, key=lambda r: (
                r.id in today, used[r.id] // MAX_REPEATS, _score(r, buying, catalogue, profile),
                used[r.id], r.id))
            if choice:
                used[choice.id] += 1
                today.add(choice.id)
                buying.update(choice.ingredients)
            day[meal] = choice
        week.append(day)
    return week


def slot(day: str, meal: str) -> str:
    return f"{day}:{meal}"


def apply_swaps(week: Week, recipes: List[Recipe], catalogue: Dict[str, Ingredient],
                profile: Profile) -> Week:
    """The week with the user's own choices; a choice that is no longer allowed is ignored."""
    allowed = {r.id: r for r in allowed_recipes(recipes, catalogue, profile)}

    def chosen(day: str, meal: str, planned: Optional[Recipe]) -> Optional[Recipe]:
        recipe = allowed.get(profile.swaps.get(slot(day, meal)))
        return recipe if recipe and meal in recipe.meals else planned

    return [{meal: chosen(name, meal, planned) for meal, planned in day.items()}
            for name, day in zip(DAYS, week)]


def swap_options(week: Week, recipes: List[Recipe], catalogue: Dict[str, Ingredient],
                 profile: Profile, day: str, meal: str) -> List[Recipe]:
    """Allowed recipes that could replace one meal, best first, by the rules of weekly_plan."""
    index = DAYS.index(day)
    today = {r.id for r in week[index].values() if r}
    others = [r for i, planned in enumerate(week) for m, r in planned.items()
              if r and (i, m) != (index, meal)]
    used = Counter(r.id for r in others)
    buying = {i for r in others for i in r.ingredients}
    options = [r for r in allowed_recipes(recipes, catalogue, profile)
               if meal in r.meals and r.id not in today]
    return sorted(options, key=lambda r: (
        used[r.id] // MAX_REPEATS, _score(r, buying, catalogue, profile), used[r.id], r.id))
