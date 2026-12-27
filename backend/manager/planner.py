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


def recipe_affinities(recipes: List[Recipe], catalogue: Dict[str, Ingredient],
                      profile: Profile) -> Dict[str, float]:
    """Rank similar meals using non-pantry ingredients as signals."""
    signatures = {
        recipe.id: {item for item in recipe.ingredients if not catalogue[item].pantry_staple}
        for recipe in recipes
    }
    rated = [
        (signatures[recipe_id], vote) for recipe_id, vote in profile.recipe_votes.items()
        if recipe_id in signatures and signatures[recipe_id]
    ]
    scores = {}
    for recipe_id, ingredients in signatures.items():
        similar = {"like": 0.0, "dislike": 0.0}
        for known, vote in rated:
            if vote in similar:
                overlap = len(ingredients & known) / len(ingredients | known)
                similar[vote] = max(similar[vote], overlap)
        scores[recipe_id] = 1.25 if profile.recipe_votes.get(recipe_id) == "like" else (
            0.75 * (similar["like"] - similar["dislike"])
        )
    return scores


def weekly_plan(recipes: List[Recipe], catalogue: Dict[str, Ingredient],
                profile: Profile) -> List[Dict[str, Optional[Recipe]]]:
    """Seven days of {meal: recipe}; None where no recipe fits.

    Balances variety, recipe votes and liked ingredients.
    """
    allowed = [
        recipe for recipe in allowed_recipes(recipes, catalogue, profile)
        if profile.recipe_votes.get(recipe.id) != "dislike"
    ]
    affinities = recipe_affinities(recipes, catalogue, profile)
    liked = set(profile.liked)
    used: Counter = Counter()
    week = []
    previous: Dict[str, Optional[Recipe]] = {}
    for _ in DAYS:
        day: Dict[str, Optional[Recipe]] = {}
        today: set = set()
        for meal in (m for m in MEALS if m in profile.meals):
            options = [r for r in allowed if meal in r.meals]
            choice = min(options, default=None, key=lambda r: (
                r.id in today,
                bool(profile.recipe_votes) and r == previous.get(meal),
                used[r.id] - affinities[r.id],
                -len(set(r.ingredients) & liked),
                r.id,
            ))
            if choice:
                used[choice.id] += 1
                today.add(choice.id)
            day[meal] = choice
        week.append(day)
        previous = day
    return week
