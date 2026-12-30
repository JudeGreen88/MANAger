"""The week that is saved: as varied as the budget allows (rule 7), chosen by code here."""
from dataclasses import replace

import pytest

import api
from manager.catalogue import load_catalogue
from manager.planner import bases, proteins
from manager.profile import MEALS
from tests.test_profile import COMPLETE

CAT = load_catalogue()
OPEN = replace(COMPLETE, meals=MEALS, allergens=(), diet="none", kashrut="keep", liked=(), disliked=(),
               people=1, flexibility_percent=0, target_weekly_budget=5000)


def planned(profile):
    week = api._weeks(profile, CAT)[1]
    return [r.id for day in week for r in day.values() if r], min(api._basket(week, profile, CAT).totals.values())


def test_nothing_repeats_when_the_budget_allows_it():
    chosen = api._choose_week(OPEN)
    recipes, _ = planned(chosen)
    assert len(set(recipes)) == 21 and chosen.repeats == 0 and chosen.mixed == 2
    assert not api._build_plan(chosen)["repeats_for_budget"]


@pytest.mark.parametrize("meals", [("dinner",), ("lunch", "dinner"), MEALS])
def test_a_lower_budget_repeats_meals_instead_of_going_over(meals):
    full = planned(api._choose_week(replace(OPEN, meals=meals)))[1]
    old = planned(replace(OPEN, meals=meals))[1]  # the rule of before: any recipe up to twice
    ceiling = max(old, full * .9)
    chosen = api._choose_week(replace(OPEN, meals=meals, target_weekly_budget=ceiling))
    recipes, price = planned(chosen)
    assert price <= ceiling
    assert len(recipes) - len(set(recipes)) <= chosen.repeats
    assert api._build_plan(chosen)["repeats_for_budget"] == (chosen.repeats > 0)


def test_an_impossible_budget_gives_the_cheapest_week_and_says_so():
    chosen = api._choose_week(replace(OPEN, target_weekly_budget=30))
    assert api._build_plan(chosen)["shopping"]["over_budget"]
    assert planned(chosen)[1] < planned(replace(chosen, repeats=0, mixed=2))[1]


def test_the_public_sample_week_is_seven_different_dinners_within_budget():
    plan = api.demo_plan()
    by_id = {r.id: r for r in api.load_recipes(CAT)}
    dinners = [by_id[meal["recipe"]["id"]] for day in plan["days"] for meal in day["meals"]]
    assert len({r.id for r in dinners}) == 7
    assert {p for r in dinners for p in proteins(r)} == {"beef", "chicken", "eggs"}
    assert not any(bases(a) & bases(b) for a, b in zip(dinners, dinners[1:]))
    assert not plan["shopping"]["over_budget"] and not plan["shopping"]["unknown"]


def test_last_weeks_recipes_return_only_when_repeats_are_not_enough():
    last = tuple(sorted(set(planned(api._choose_week(OPEN))[0])))
    following = replace(OPEN, last_week=last)
    cheapest = planned(api._choose_week(replace(following, target_weekly_budget=30)))[1]  # over budget: no return
    enough = api._choose_week(replace(following, target_weekly_budget=cheapest))
    assert enough.repeats and not enough.brought_back
    tighter = api._choose_week(replace(following, target_weekly_budget=cheapest - 1))
    assert tighter.brought_back and planned(tighter)[1] <= cheapest - 1
