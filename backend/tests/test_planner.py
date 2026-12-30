"""Recipes and weekly plan (test data), including completion criterion 6."""
from collections import Counter
from dataclasses import replace
from itertools import combinations

import pytest

from manager.catalogue import ALLERGENS, load_catalogue
from manager.filters import recipe_violations
from manager.planner import (BASES, DAYS, PROTEINS, allowed_recipes, apply_swaps, bases, proteins, slot,
                             swap_options, weekly_plan)
from manager.profile import DIETS, KASHRUT_ANSWERS, MEALS, Profile
from manager.recipes import Recipe, RecipeError, _check, load_recipes, nutrition
from tests.test_profile import COMPLETE

CAT = load_catalogue()
RECIPES = load_recipes(CAT)
OPEN = replace(COMPLETE, meals=MEALS, allergens=(), diet="none", kashrut="not_a_factor",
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
            for kashrut in KASHRUT_ANSWERS:
                p = replace(OPEN, allergens=allergens, diet=diet, kashrut=kashrut)
                for day in weekly_plan(RECIPES, CAT, p):
                    for r in filter(None, day.values()):
                        assert not recipe_violations(list(r.ingredients), CAT, p.restrictions())



def test_meat_with_dairy_needs_the_explicit_kashrut_answer():
    """Tags are read directly, so this does not rely on the filter it checks."""
    def mixed(p):
        return {r.id for r in allowed_recipes(RECIPES, CAT, p)
                if {"meat", "dairy"} <= {CAT[i].kashrut for i in r.ingredients}
                or any(CAT[i].non_kosher for i in r.ingredients)}

    assert mixed(OPEN)
    assert not mixed(replace(OPEN, kashrut="keep")) and not mixed(replace(OPEN, kashrut=None))


@pytest.mark.parametrize("allergen,food", [("fish", "salmon"), ("fish", "tuna_can"),
                                           ("sesame", "tahini"), ("sesame", "hummus_ready")])
def test_fish_and_sesame_allergies_are_respected(allergen, food):
    assert any(food in r.ingredients for r in RECIPES)
    allowed = allowed_recipes(RECIPES, CAT, replace(OPEN, allergens=(allergen,)))
    assert all(food not in r.ingredients for r in allowed)


def test_enough_gluten_free_breakfasts_for_a_week():
    p = replace(OPEN, allergens=("gluten",), kashrut="keep")
    assert sum("breakfast" in r.meals for r in allowed_recipes(RECIPES, CAT, p)) >= 7


def test_plan_reuses_ingredients_without_repeating_a_recipe_too_often():
    week = weekly_plan(RECIPES, CAT, replace(OPEN, meals=("lunch", "dinner")))
    meals = [r for day in week for r in day.values()]
    assert max(Counter(r.id for r in meals).values()) <= 2
    bought = {i for r in meals for i in r.ingredients if not CAT[i].pantry_staple}
    assert len(bought) <= len(meals)  # test data: 14 meals from at most 14 products


def test_liked_food_is_planned():
    week = weekly_plan(RECIPES, CAT, replace(OPEN, liked=("salmon",)))
    assert any("salmon" in r.ingredients for day in week for r in day.values())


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


def test_every_recipe_and_ingredient_has_a_hebrew_text():
    catalogue = load_catalogue()
    assert all(i.name_he for i in catalogue.values())
    assert all(r.name_he and r.steps_he for r in load_recipes(catalogue))


def options(p, day="Tuesday", meal="dinner"):
    week = apply_swaps(weekly_plan(RECIPES, CAT, p), RECIPES, CAT, p)
    return week, swap_options(week, RECIPES, CAT, p, day, meal)


def test_swap_options_fit_the_meal_and_are_new_that_day():
    week, found = options(OPEN)
    today = {r.id for r in week[DAYS.index("Tuesday")].values()}
    assert len(found) >= 3 and all("dinner" in r.meals and r.id not in today for r in found)
    others = Counter(r.id for day in week for r in day.values())
    others[week[DAYS.index("Tuesday")]["dinner"].id] -= 1
    assert all(others[r.id] < 2 for r in found[:3])


def test_swap_options_never_break_a_restriction():
    for allergens in [(), *((a,) for a in ALLERGENS)]:
        for diet in DIETS:
            for kashrut in KASHRUT_ANSWERS:
                p = replace(OPEN, allergens=allergens, diet=diet, kashrut=kashrut, disliked=("tomato",))
                for meal in MEALS:
                    for r in options(p, meal=meal)[1]:
                        assert not recipe_violations(list(r.ingredients), CAT, p.restrictions())
                        assert "tomato" not in r.ingredients


def test_a_swap_changes_one_meal_only():
    week, found = options(OPEN)
    p = replace(OPEN, swaps={slot("Tuesday", "dinner"): found[0].id})
    changed, _ = options(p)
    different = [(day, meal) for day, a, b in zip(DAYS, week, changed) for meal in a if a[meal] != b[meal]]
    assert different == [("Tuesday", "dinner")] and changed[2]["dinner"] == found[0]


def test_a_saved_swap_that_is_no_longer_allowed_is_ignored():
    meat = next(r for r in RECIPES if "chicken_breast" in r.ingredients and "dinner" in r.meals)
    breakfast = next(r for r in RECIPES if r.meals == ("breakfast",))
    for swap, p in ((meat.id, replace(OPEN, diet="vegan")), (breakfast.id, OPEN), ("gone", OPEN)):
        planned = weekly_plan(RECIPES, CAT, p)
        assert apply_swaps(planned, RECIPES, CAT, replace(p, swaps={"Tuesday:dinner": swap})) == planned


def recipe_ids(week):
    return [r.id for day in week for r in day.values() if r]


def test_next_week_avoids_last_weeks_recipes():
    last = set(recipe_ids(weekly_plan(RECIPES, CAT, OPEN)))
    following = weekly_plan(RECIPES, CAT, replace(OPEN, last_week=tuple(last)))
    assert len(recipe_ids(following)) == 21 and not last & set(recipe_ids(following))


def test_last_weeks_recipes_return_only_when_the_others_are_used_twice():
    p = replace(OPEN, diet="vegan", allergens=("gluten", "soy", "nuts", "sesame"))  # too few recipes for two weeks
    last = set(recipe_ids(weekly_plan(RECIPES, CAT, p)))
    week = weekly_plan(RECIPES, CAT, replace(p, last_week=tuple(last)))
    used = Counter(recipe_ids(week))
    assert len(recipe_ids(week)) == 21 and last & set(used)
    for r in allowed_recipes(RECIPES, CAT, p):
        if r.id not in last and "breakfast" in r.meals:
            assert used[r.id] >= 2, r.id


def test_swap_suggestions_start_with_recipes_that_were_not_in_last_week():
    last = tuple(r.id for r in RECIPES if "dinner" in r.meals)[:20]
    p = replace(OPEN, last_week=last)
    week = weekly_plan(RECIPES, CAT, p)
    options = swap_options(week, RECIPES, CAT, p, "Tuesday", "dinner")
    assert options and options[0].id not in last


VARIED = replace(OPEN, repeats=0)


def test_every_meal_of_a_varied_week_is_a_different_recipe():
    for meals in (("dinner",), ("lunch", "dinner"), MEALS):
        for liked in ((), ("chickpeas_can",), ("chicken_breast",), ("eggs", "pasta")):
            week = recipe_ids(weekly_plan(RECIPES, CAT, replace(VARIED, meals=meals, liked=liked)))
            assert len(set(week)) == len(week) == 7 * len(meals), (meals, liked)


@pytest.mark.parametrize("liked", [(), ("chickpeas_can",), ("chicken_breast",), ("eggs",), ("pasta",), ("rice",),
                                   ("ground_beef", "chicken_breast", "eggs")])
def test_dinners_change_base_every_day_and_need_few_proteins(liked):
    week = [day["dinner"] for day in weekly_plan(RECIPES, CAT, replace(VARIED, meals=("dinner",), liked=liked))]
    assert not any(bases(a) & bases(b) for a, b in zip(week, week[1:]))
    assert len({protein for r in week for protein in proteins(r)}) <= 3


def test_repeats_are_limited_and_never_on_the_next_day():
    for mixed in (0, 1, 2):
        for repeats in range(8):
            week = weekly_plan(RECIPES, CAT, replace(VARIED, meals=("lunch", "dinner"), repeats=repeats, mixed=mixed))
            planned = recipe_ids(week)
            assert len(planned) - len(set(planned)) <= repeats and max(Counter(planned).values()) <= 2
            for today, tomorrow in zip(week, week[1:]):
                assert not {r.id for r in today.values()} & {r.id for r in tomorrow.values()}


def test_a_varied_week_has_no_gaps_when_few_recipes_fit():
    p = replace(VARIED, diet="vegan", allergens=("gluten",))
    assert len(recipe_ids(weekly_plan(RECIPES, CAT, p))) == 21


def test_beef_can_be_planned_when_keeping_kosher():
    allowed = allowed_recipes(RECIPES, CAT, replace(OPEN, kashrut="keep"))
    assert sum("ground_beef" in r.ingredients for r in allowed) >= 3


def test_proteins_and_bases_are_catalogue_ingredients():
    assert not (set(PROTEINS) | set(BASES)) - set(CAT)


def test_weeks_saved_before_the_variety_rule_do_not_change():
    old = Profile.from_dict({k: v for k, v in OPEN.to_dict().items() if k not in ("repeats", "mixed")})
    assert old.repeats is None
    assert max(Counter(recipe_ids(weekly_plan(RECIPES, CAT, old))).values()) == 2
