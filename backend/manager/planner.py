"""A week of meals from the test recipes that fit the user.

Code filters the recipes first. The meals Claude chose (manager/claude_planner.py) are used
where they keep the rules below; code chooses the others, or all of them if there are none.
"""
from __future__ import annotations

from collections import Counter
from types import MappingProxyType
from typing import Dict, FrozenSet, List, Mapping, Optional, Set, Tuple

from manager.catalogue import Ingredient
from manager.filters import recipe_violations
from manager.profile import MEALS, Profile
from manager.recipes import Recipe

DAYS = ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday")
MAX_REPEATS = 2  # per week, while other recipes are left
MAX_PROTEINS = 3  # different ones to buy for the lunches and dinners of a week, while they give enough recipes
SAME_PROTEIN_WEIGHT = 1  # new ingredients that are worth buying to change the protein
LIKED_WEIGHT = 3  # enough for a liked food with one recipe to be planned

PROTEINS = {
    "chicken_breast": "chicken", "ground_beef": "beef", "salmon": "fish", "tuna_can": "fish", "eggs": "eggs",
    "tofu": "tofu", "kidney_beans_can": "beans",
    "chickpeas_can": "chickpeas", "chickpea_flour": "chickpeas", "hummus_ready": "chickpeas",
    "grated_cheese": "cheese", "bulgarian_cheese": "cheese", "cottage": "cheese", "white_cheese": "cheese",
}
# What fills the plate. Two days in a row on the same base feel like the same meal, whatever goes with it.
BASES = {
    "pasta": "pasta", "noodles": "pasta", "rice": "rice", "bulgur": "bulgur",
    "bread": "bread", "pita": "bread", "tortillas": "bread", "rice_cakes": "bread",
    "oats": "oats", "oats_gf": "oats",
}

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


def _tags(recipe: Recipe, tags: Dict[str, str]) -> FrozenSet[str]:
    return frozenset(tags[i] for i in recipe.ingredients if i in tags)


def proteins(recipe: Recipe) -> FrozenSet[str]:
    return _tags(recipe, PROTEINS)


def bases(recipe: Recipe) -> FrozenSet[str]:
    return _tags(recipe, BASES)


def _score(recipe: Recipe, buying: Set[str], catalogue: Dict[str, Ingredient], profile: Profile) -> int:
    """Lower is better: ingredients not bought yet, less the liked ones."""
    new = {i for i in recipe.ingredients if not catalogue[i].pantry_staple} - buying
    return len(new) - LIKED_WEIGHT * len(set(recipe.ingredients) & set(profile.liked))


def weekly_plan(recipes: List[Recipe], catalogue: Dict[str, Ingredient], profile: Profile,
                suggested: Mapping[str, str] = MappingProxyType({})) -> Week:
    """Seven days of {meal: recipe}; None where no recipe fits.

    `suggested` maps slot(day, meal) to a recipe id. A suggestion is used only if the recipe is
    allowed, suits the meal and repeats no more than the best other option.

    To keep the basket small, prefers recipes that need few ingredients not already
    in the week's list; a liked ingredient makes up for LIKED_WEIGHT new ones. Recipes of last week
    (profile.avoided) come after all others that may still be used.

    Every meal of the week is a different recipe, except profile.repeats meals that may bring one back a
    second time to keep the price down, and never on the next day. profile.mixed adds:
      2  the lunches and dinners are cooked from a few proteins (MAX_PROTEINS), and as in 1
      1  the base of a meal (pasta, rice, bread...) changes from one day to the next
      0  nothing
    All of this gives way when too few recipes fit. Weeks saved before this rule (repeats is None) keep
    the old one: any recipe up to twice.
    """
    allowed = allowed_recipes(recipes, catalogue, profile)
    avoided = profile.avoided()
    used: Counter = Counter()
    buying: set = set()
    cooking: set = set()  # the proteins of the lunches and dinners so far
    yesterday: Dict[str, Recipe] = {}

    def times_used(recipe: Recipe) -> int:
        """0 while the recipe may be used freely."""
        times = used[recipe.id]
        if profile.repeats is None:
            return times // MAX_REPEATS
        can_repeat = sum(used.values()) - len(used) < profile.repeats
        return 0 if times == 1 and can_repeat else times

    week = []
    for name in DAYS:
        day: Dict[str, Optional[Recipe]] = {}
        today: set = set()

        def repeats(recipe: Recipe, meal: str) -> Tuple[int, ...]:
            rank = (recipe.id in today, times_used(recipe), recipe.id in avoided)
            if profile.repeats is None:
                return rank
            before = yesterday.get(meal)
            same_base = profile.mixed >= 1 and before is not None and bool(bases(recipe) & bases(before))
            extra = 0
            if profile.mixed >= 2 and meal != "breakfast":
                extra = max(0, len(cooking | proteins(recipe)) - MAX_PROTEINS)
            return rank + (recipe in yesterday.values(), same_base, extra)

        def cost(recipe: Recipe, meal: str) -> int:
            """The score, plus a little for a protein that was just eaten, so that they take turns."""
            score = _score(recipe, buying, catalogue, profile)
            if profile.repeats is None:
                return score
            near = [r for r in (*day.values(), yesterday.get(meal)) if r]
            return score + SAME_PROTEIN_WEIGHT * sum(bool(proteins(recipe) & proteins(r)) for r in near)

        for meal in (m for m in MEALS if m in profile.meals):
            options = [r for r in allowed if meal in r.meals]
            fewest = min((repeats(r, meal) for r in options), default=None)
            options = [r for r in options if repeats(r, meal) == fewest]
            wanted = suggested.get(slot(name, meal))
            choice = next((r for r in options if r.id == wanted), None) or min(
                options, default=None,
                key=lambda r: (cost(r, meal), used[r.id], r.id))
            if choice:
                used[choice.id] += 1
                today.add(choice.id)
                buying.update(choice.ingredients)
                if meal != "breakfast":
                    cooking.update(proteins(choice))
            day[meal] = choice
        week.append(day)
        yesterday = {meal: recipe for meal, recipe in day.items() if recipe}
    return week


def slot(day: str, meal: str) -> str:
    return f"{day}:{meal}"


def apply_swaps(week: Week, recipes: List[Recipe], catalogue: Dict[str, Ingredient],
                profile: Profile) -> Week:
    """The week with the user's own choices."""
    return apply_choices(week, profile.swaps, recipes, catalogue, profile)


def apply_choices(week: Week, choices: Mapping[str, str], recipes: List[Recipe],
                  catalogue: Dict[str, Ingredient], profile: Profile) -> Week:
    """The week with the recipes of `choices` (slot -> id); a choice that is no longer allowed is ignored."""
    allowed = {r.id: r for r in allowed_recipes(recipes, catalogue, profile)}

    def chosen(day: str, meal: str, planned: Optional[Recipe]) -> Optional[Recipe]:
        recipe = allowed.get(choices.get(slot(day, meal)))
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
    avoided = profile.avoided()
    limit = MAX_REPEATS if profile.repeats is None else 1
    options = [r for r in allowed_recipes(recipes, catalogue, profile)
               if meal in r.meals and r.id not in today]
    return sorted(options, key=lambda r: (
        used[r.id] // limit, r.id in avoided, _score(r, buying, catalogue, profile),
        used[r.id], r.id))
