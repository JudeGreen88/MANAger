"""The week that is saved: as varied as the budget allows (rule 7), chosen by code here."""
from dataclasses import replace

import pytest

import api
from manager.catalogue import load_catalogue
from manager.planner import bases, proteins, weekly_plan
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
    assert planned(chosen)[1] < planned(replace(chosen, repeats=0, mixed=2, week={}))[1]


def test_the_public_sample_week_is_seven_different_dinners_within_budget():
    plan = api.demo_plan()
    by_id = {r.id: r for r in api.load_recipes(CAT)}
    dinners = [by_id[meal["recipe"]["id"]] for day in plan["days"] for meal in day["meals"]]
    assert len({r.id for r in dinners}) == 7
    assert {p for r in dinners for p in proteins(r)} == {"beef", "chicken", "eggs"}
    assert not any(bases(a) & bases(b) for a, b in zip(dinners, dinners[1:]))
    assert not plan["shopping"]["over_budget"] and not plan["shopping"]["unknown"]


def test_last_weeks_recipes_return_only_when_nothing_else_fits():
    following = replace(OPEN, meals=("dinner",))
    following = replace(following, last_week=tuple(sorted(set(planned(api._choose_week(following))[0]))))
    returned = []
    for ceiling in (200, 90, 75, 70, 65, 60, 55, 50):
        chosen = api._choose_week(replace(following, target_weekly_budget=ceiling))
        if planned(chosen)[1] <= ceiling:
            returned.append(bool(chosen.brought_back))
        else:
            assert api._build_plan(chosen)["shopping"]["over_budget"]
            assert len(chosen.brought_back) <= 7 // 3 and len(set(chosen.week.values())) == 7
    assert returned and returned == sorted(returned)  # never before a tighter budget needs it


@pytest.mark.parametrize("limits", [{}, {"allergens": ("dairy",)}, {"diet": "vegetarian"}, {"diet": "vegan"}], ids=str)
@pytest.mark.parametrize("budget", [30, 220])
def test_a_week_over_the_budget_is_still_varied(limits, budget):
    """Repeating meals is worth it only when it makes the week fit."""
    chosen = api._choose_week(replace(OPEN, **limits, target_weekly_budget=budget))
    recipes, price = planned(chosen)
    if price > budget:
        assert len(set(recipes)) == 21
        assert not api._build_plan(chosen)["repeats_for_budget"]


@pytest.mark.parametrize("limits", [{}, {"allergens": ("gluten",)}, {"diet": "vegan"}], ids=str)
def test_a_following_week_that_cannot_fit_is_not_much_dearer_than_it_has_to_be(limits):
    first = api._choose_week(replace(OPEN, **limits, target_weekly_budget=30))
    following = replace(first, last_week=tuple(sorted(set(first.week.values()))))
    chosen = api._choose_week(following)
    recipes, price = planned(chosen)
    assert len(set(recipes)) == 21
    without = api._choose_week(replace(following, target_weekly_budget=5000))  # no last-week recipe for the price
    assert price < planned(without)[1]
    forced = len(set(following.last_week) & set(without.week.values()))  # too few other recipes
    assert len(set(following.last_week) & set(recipes)) <= max(7, forced)


def test_last_weeks_recipes_return_before_a_meal_repeats_within_the_week():
    first = api._choose_week(replace(OPEN, target_weekly_budget=30))
    following = replace(first, last_week=tuple(sorted(set(first.week.values()))), flexibility_percent=0)
    ceiling = planned(first)[1] + 30  # closer to the lowest price possible, some meals repeat as well
    chosen = api._choose_week(replace(following, target_weekly_budget=ceiling))
    assert planned(chosen)[1] <= ceiling and chosen.brought_back
    assert len(set(chosen.week.values())) == 21 and not chosen.repeats


# Four disliked foods leave 28 of 69 recipes, 8 of them for lunch. Test data.
FEW_RECIPES = replace(OPEN, age=24, sex="male", height_cm=177, weight_kg=80, training_per_week=3, goal="gain",
                      kashrut="keep", disliked=("onion", "garlic", "red_pepper", "carrot"), neighbourhood="rehavia",
                      flexibility_percent=0)


@pytest.mark.parametrize("budget, different", [(297, 19), (280, 18), (260, 16), (240, 13)])
def test_a_week_with_few_recipes_repeats_no_more_than_the_budget_needs(budget, different):
    chosen = api._choose_week(replace(FEW_RECIPES, target_weekly_budget=budget))
    recipes, price = planned(chosen)
    assert price <= budget and len(set(recipes)) >= different
    days = [tuple(chosen.week[f"{day}:{meal}"] for meal in MEALS) for day in api.DAYS]
    assert len(set(days)) == 7, "two days are the same"
    assert all(len(set(day)) == 3 for day in days)
    assert max(recipes.count(r) for r in recipes) <= 2


def test_the_same_answers_always_give_the_same_week():
    tight = replace(FEW_RECIPES, target_weekly_budget=260)
    assert api._choose_week(tight) == api._choose_week(tight)


def test_meals_become_cheaper_before_any_repeats():
    varied = planned(api._choose_week(OPEN))[1]
    chosen = api._choose_week(replace(OPEN, target_weekly_budget=round(varied * .8, 2)))
    recipes, price = planned(chosen)
    assert price <= varied * .8 and len(set(recipes)) == 21
    by_id = {r.id: r for r in api.load_recipes(CAT)}
    for meal in MEALS:
        week = [by_id[chosen.week[f"{day}:{meal}"]] for day in api.DAYS]
        assert not any(bases(a) & bases(b) for a, b in zip(week, week[1:])) or meal == "breakfast"


ANSWERS = [dict(meals=meals, **limits) for meals in (("dinner",), ("lunch", "dinner"), MEALS)
           for limits in ({}, {"allergens": ("dairy",)}, {"allergens": ("eggs",)}, {"diet": "vegetarian"},
                          {"diet": "vegan", "allergens": ("gluten",)}, {"liked": ("ground_beef",)})]


@pytest.mark.parametrize("answers", ANSWERS, ids=str)
def test_the_app_never_says_over_budget_when_the_rule_of_before_fits(answers):
    """Rule 7. A varied week costs more, so on a tight budget the week of before must still be found."""
    old = planned(replace(OPEN, **answers))  # repeats is None: planned as before 2026-12-30
    chosen = api._choose_week(replace(OPEN, **answers, target_weekly_budget=old[1]))
    plan = api._build_plan(chosen)
    assert not plan["shopping"]["over_budget"] and planned(chosen)[1] <= old[1]
    if chosen.repeats is None:
        assert plan["repeats_for_budget"] == (len(set(planned(chosen)[0])) < len(planned(chosen)[0]))


def test_new_recipes_do_not_change_a_saved_week(monkeypatch):
    everything = api.load_recipes(CAT)
    fewer = [r for r in everything if "ground_beef" not in r.ingredients]
    answers = replace(OPEN, liked=("ground_beef",))  # would take every beef recipe it can
    monkeypatch.setattr(api, "load_recipes", lambda catalogue: fewer)
    chosen = api._choose_week(answers)
    week = planned(chosen)
    monkeypatch.setattr(api, "load_recipes", lambda catalogue: everything)
    assert planned(chosen) == week
    assert set(planned(api._choose_week(answers))[0]) - {r.id for r in fewer}


def test_a_week_saved_before_its_meals_were_kept_leaves_out_the_newer_recipes():
    for liked in ((), ("ground_beef",)):
        old = replace(OPEN, liked=liked, meals=("lunch", "dinner"))
        known = [r for r in api.load_recipes(CAT) if r.id not in api.ADDED_SINCE]
        assert api._weeks(old, CAT)[0] == weekly_plan(known, CAT, old)


def test_a_saved_meal_that_is_no_longer_allowed_is_replaced():
    """Criterion 6: the restrictions are checked on every visit, not only when the week is chosen."""
    chosen = api._choose_week(OPEN)
    dairy_free = replace(chosen, allergens=("dairy",))
    week = api._weeks(dairy_free, CAT)[1]
    assert all(r and not any("dairy" in CAT[i].allergens for i in r.ingredients) for day in week for r in day.values())
