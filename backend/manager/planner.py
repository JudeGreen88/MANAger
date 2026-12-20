"""A week of meals chosen by code from the test recipes.

A stand-in for the AI step: the same filtering applies first, so whatever
picks the recipes only ever sees allowed ones.
"""
from __future__ import annotations

from collections import Counter
from typing import Dict, List, Optional

from manager.catalogue import Ingredient
from manager.filters import recipe_violations
from manager.profile import MEALS, Profile
from manager.recipes import Recipe

DAYS = ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday")


def allowed_recipes(recipes: List[Recipe], catalogue: Dict[str, Ingredient],
                    profile: Profile) -> List[Recipe]:
    """Recipes with no restriction conflict and no disliked ingredient."""
    restrictions = profile.restrictions()
    return [
        r for r in recipes
        if not recipe_violations(list(r.ingredients), catalogue, restrictions)
        and not set(r.ingredients) & set(profile.disliked)
    ]


def weekly_plan(recipes: List[Recipe], catalogue: Dict[str, Ingredient],
                profile: Profile) -> List[Dict[str, Optional[Recipe]]]:
    """Seven days of {meal: recipe}; None where no recipe fits.

    Spreads repeats evenly and, between equals, prefers liked ingredients.
    """
    allowed = allowed_recipes(recipes, catalogue, profile)
    used: Counter = Counter()
    week = []
    for _ in DAYS:
        day: Dict[str, Optional[Recipe]] = {}
        today: set = set()
        for meal in (m for m in MEALS if m in profile.meals):
            options = [r for r in allowed if meal in r.meals]
            choice = min(options, default=None, key=lambda r: (
                r.id in today, used[r.id], -len(set(r.ingredients) & set(profile.liked)), r.id))
            if choice:
                used[choice.id] += 1
                today.add(choice.id)
            day[meal] = choice
        week.append(day)
    return week
