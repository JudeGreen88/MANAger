"""Recipes and weekly plan (test data), including completion criterion 6."""
from dataclasses import replace
from itertools import combinations

import pytest

from manager.catalogue import ALLERGENS, load_catalogue
from manager.filters import recipe_violations
from manager.planner import allowed_recipes, recipe_affinities, weekly_plan
from manager.profile import DIETS, MEALS
from manager.recipes import Recipe, RecipeError, _check, load_recipes, nutrition
from tests.test_profile import COMPLETE

CAT = load_catalogue()
RECIPES = load_recipes(CAT)
OPEN = replace(COMPLETE, meals=MEALS, allergens=(), diet="none", kosher=False,
               liked=(), disliked=())


def recipe(**changes):
    base = dict(id="x", name="Test data", meals=("lunch",), minutes=10,
                ingredients={"eggs": 2}, steps="-", is_test_data=True)
    return Recipe(**{**base, **changes})


def test_recipes_are_labelled_test_data():
    assert RECIPES and all(r.is_test_data for r in RECIPES)


def test_nutrition_by_hand():
    n = nutrition({"eggs": 2, "bread": 100}, CAT)
    assert (n.kcal, n.protein) == pytest.approx((143 + 250, 13 + 9))


@pytest.mark.parametrize("changes", [
    {"ingredients": {"unicorn": 1}},
    {"ingredients": {"chicken_breast": 100, "milk": 100}},
    {"ingredients": {"eggs": 0}},
    {"minutes": 45},
    {"meals": ("brunch",)},
])
def test_bad_recipes_are_refused(changes):
    with pytest.raises(RecipeError):
        _check(recipe(**changes), CAT)


def test_no_plan_ever_breaks_a_restriction():
    sets = [c for n in range(len(ALLERGENS) + 1) for c in combinations(sorted(ALLERGENS), n)]
    for allergens in sets:
        for diet in DIETS:
            for kosher in (False, True):
                p = replace(OPEN, allergens=allergens, diet=diet, kosher=kosher)
                for day in weekly_plan(RECIPES, CAT, p):
                    for r in filter(None, day.values()):
                        assert not recipe_violations(list(r.ingredients), CAT, p.restrictions())


def test_plan_has_seven_days_of_the_chosen_meals():
    week = weekly_plan(RECIPES, CAT, replace(OPEN, meals=("dinner", "breakfast")))
    assert len(week) == 7 and all(list(d) == ["breakfast", "dinner"] for d in week)
    assert all(all(d.values()) for d in week)


def test_disliked_food_is_left_out():
    p = replace(OPEN, disliked=("tomato",))
    assert all("tomato" not in r.ingredients for r in allowed_recipes(RECIPES, CAT, p))


def test_gaps_are_marked():
    p = replace(OPEN, disliked=tuple(CAT))
    assert all(v is None for d in weekly_plan(RECIPES, CAT, p) for v in d.values())


def test_recipe_votes_promote_likes_and_remove_dislikes():
    p = replace(OPEN, meals=("dinner",), recipe_votes={"tofu_rice": "like", "chicken_rice": "dislike"})
    week = weekly_plan(RECIPES, CAT, p)
    assert week[0]["dinner"].id == "tofu_rice"
    assert all(day["dinner"].id != "chicken_rice" for day in week)
    assert all(a["dinner"].id != b["dinner"].id for a, b in zip(week, week[1:]))
    related = replace(p, recipe_votes={"tofu_rice": "like"})
    scores = recipe_affinities(RECIPES, CAT, related)
    assert scores["tofu_scramble"] > scores["oat_porridge"]


def test_likes_never_override_profile_restrictions():
    p = replace(COMPLETE, recipe_votes={"chicken_rice": "like", "cottage_pasta": "like"})
    week = weekly_plan(RECIPES, CAT, p)
    assert all(entry.id not in p.recipe_votes for day in week for entry in filter(None, day.values()))
