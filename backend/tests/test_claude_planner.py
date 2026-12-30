"""Claude's choices are only suggestions: code checks them, and code is the backup.

The API client is faked; nothing here reaches the network.
"""
import json
import random
from collections import Counter
from dataclasses import replace
from itertools import combinations
from types import SimpleNamespace

import anthropic
import httpx2
import pytest

import api
from manager import claude_planner
from manager.catalogue import ALLERGENS, load_catalogue
from manager.filters import recipe_violations
from manager.planner import allowed_recipes, DAYS, MAX_REPEATS, slot, weekly_plan
from manager.profile import DIETS, KASHRUT_ANSWERS, MEALS
from manager.recipes import load_recipes
from tests.test_profile import COMPLETE

CAT = load_catalogue()
RECIPES = load_recipes(CAT)
OPEN = replace(COMPLETE, meals=MEALS, allergens=(), diet="none", kashrut="not_a_factor",
               liked=(), disliked=(), target_weekly_budget=5000)
REQUEST = httpx2.Request("POST", "https://example.test")


def ids(week):
    return {slot(name, meal): r and r.id for name, day in zip(DAYS, week) for meal, r in day.items()}


def reply(choices, stop_reason="end_turn"):
    rows = [dict(zip(("day", "meal"), key.split(":")), recipe_id=r) for key, r in choices.items()]
    return SimpleNamespace(
        stop_reason=stop_reason, usage=SimpleNamespace(input_tokens=5000, output_tokens=1000),
        content=[SimpleNamespace(type="thinking", thinking=""),
                 SimpleNamespace(type="text", text=json.dumps({"week": rows}))])


@pytest.fixture
def claude(monkeypatch):
    """Set .result to a reply or an error; .requests records what was sent."""
    fake = SimpleNamespace(result=None, requests=[])

    class Client:
        def __init__(self, **options):
            self.messages = self

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def create(self, **request):
            fake.requests.append(request)
            if isinstance(fake.result, Exception):
                raise fake.result
            return fake.result

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-data-key")
    monkeypatch.setattr(anthropic, "Anthropic", Client)
    return fake


def other_week(profile=OPEN):
    """A valid week that differs from the code's own: the code's week, one day later."""
    own = weekly_plan(RECIPES, CAT, profile)
    return ids(own[1:] + own[:1])


def test_a_valid_week_is_used_as_chosen(claude):
    claude.result = reply(other_week())
    assert api._claude_week(OPEN) == other_week() != ids(weekly_plan(RECIPES, CAT, OPEN))


def test_no_suggestion_ever_breaks_a_restriction():
    """Criterion 6, with Claude suggesting every recipe there is, allowed or not."""
    for n in range(len(ALLERGENS) + 1):
        for allergens in combinations(sorted(ALLERGENS), n):
            for diet in DIETS:
                for kashrut in KASHRUT_ANSWERS:
                    p = replace(OPEN, allergens=allergens, diet=diet, kashrut=kashrut)
                    shift = n * 7
                    wanted = {slot(d, m): RECIPES[(i * 3 + j + shift) % len(RECIPES)].id
                              for i, d in enumerate(DAYS) for j, m in enumerate(MEALS)}
                    for day in weekly_plan(RECIPES, CAT, p, wanted):
                        for meal, r in day.items():
                            assert r is None or meal in r.meals
                            assert r is None or not recipe_violations(list(r.ingredients), CAT, p.restrictions())


def test_bad_choices_are_replaced_one_by_one(claude):
    good = other_week()
    breakfast_only = next(r.id for r in RECIPES if r.meals == ("breakfast",))
    bad = {"Sunday:lunch": "unicorn", "Monday:dinner": breakfast_only, "Someday:lunch": good["Sunday:lunch"]}
    claude.result = reply({**good, **bad})
    kept = api._claude_week(OPEN)
    assert not set(bad) & set(kept) and len(kept) > 14
    assert all(ids(weekly_plan(RECIPES, CAT, OPEN, kept)).values())


def test_one_recipe_all_week_is_not_accepted():
    dinner = next(r.id for r in RECIPES if "dinner" in r.meals)
    week = ids(weekly_plan(RECIPES, CAT, OPEN, {slot(d, "dinner"): dinner for d in DAYS}))
    assert Counter(week.values())[dinner] == MAX_REPEATS


def test_a_week_over_budget_keeps_what_it_can_of_claudes_choices(claude):
    cost = lambda profile: min(api._basket(api._weeks(profile, CAT)[1], profile, CAT).totals.values())
    costs = api._serving_costs(RECIPES, OPEN)
    ranked = sorted((r for r in RECIPES if costs[r.id]), key=lambda r: -costs[r.id])
    dear, used = {}, set()
    for d in DAYS:
        for meal in MEALS:
            dear[slot(d, meal)] = next(r.id for r in ranked if meal in r.meals and r.id not in used)
            used.add(dear[slot(d, meal)])
    claude.result = reply(dear)
    rich = api._choose_week(OPEN)
    assert rich.claude_week
    ceiling = round(cost(rich) * .9, 2)
    chosen = api._choose_week(replace(OPEN, target_weekly_budget=ceiling, flexibility_percent=0))
    assert cost(chosen) <= ceiling and len(set(chosen.week.values())) == 21
    assert chosen.claude_week and chosen.claude_week.items() < rich.claude_week.items()
    assert all(chosen.week[place] == recipe_id for place, recipe_id in chosen.claude_week.items())


@pytest.mark.parametrize("budget", [297, 260, 100])
@pytest.mark.parametrize("seed", range(4))
def test_a_tight_budget_does_not_throw_all_of_claudes_choices_away(claude, budget, seed):
    """Four disliked foods leave few recipes; the week that fits used to be the code's alone. Test data."""
    profile = replace(OPEN, sex="male", height_cm=177, weight_kg=80, training_per_week=3, goal="gain", kashrut="keep",
                      disliked=("onion", "garlic", "red_pepper", "carrot"), neighbourhood="rehavia",
                      target_weekly_budget=budget, flexibility_percent=0)
    cost = lambda chosen: min(api._basket(api._weeks(chosen, CAT)[1], chosen, CAT).totals.values())
    repeated = lambda chosen: len(chosen.week) - len(set(chosen.week.values()))
    claude.result = reply({})
    alone = api._choose_week(profile)
    assert not alone.claude_week

    allowed, chance, suggested = allowed_recipes(RECIPES, CAT, profile), random.Random(seed), {}
    for d in DAYS:
        for meal in MEALS:
            others = [r.id for r in allowed if meal in r.meals and r.id not in suggested.values()]
            suggested[slot(d, meal)] = chance.choice(others or [r.id for r in allowed if meal in r.meals])
    claude.result = reply(suggested)
    chosen = api._choose_week(profile)
    assert chosen.claude_week and api._build_plan(chosen)["chosen_by_claude"]
    assert all(chosen.week[place] == suggested[place] == recipe_id for place, recipe_id in chosen.claude_week.items())
    assert cost(chosen) <= max(budget, cost(alone)) and repeated(chosen) <= repeated(alone)


@pytest.mark.parametrize("result", [
    anthropic.APITimeoutError(REQUEST),
    anthropic.APIConnectionError(request=REQUEST),
    anthropic.AuthenticationError("no", response=httpx2.Response(401, request=REQUEST), body=None),
    anthropic.RateLimitError("no", response=httpx2.Response(429, request=REQUEST), body=None),
    reply({}, stop_reason="refusal"),
    reply({}, stop_reason="max_tokens"),
    reply({}),
    SimpleNamespace(stop_reason="end_turn", usage=None, content=[]),
    SimpleNamespace(stop_reason="end_turn", usage=None, content=[SimpleNamespace(type="text", text='{"week": [1]}')]),
])
def test_any_failure_leaves_the_choice_to_the_code(claude, result):
    claude.result = result
    assert api._claude_week(OPEN) == {}


def test_without_a_key_claude_is_not_asked(claude, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", " ")
    assert api._claude_week(OPEN) == {} and not claude.requests


def test_only_allowed_recipes_and_no_personal_data_are_sent(claude):
    claude.result = reply({})
    p = replace(COMPLETE, meals=("dinner",), allergens=("gluten",), diet="vegetarian", kashrut="keep",
                neighbourhood="rehavia", weight_kg=73.5)
    api._claude_week(p)
    sent = json.loads(claude.requests[0]["messages"][0]["content"])
    assert set(sent) == {"days", "meals_to_plan", "eating_style", "liked_ingredients", "recipes"}
    by_id = {r.id: r for r in RECIPES}
    for listed in sent["recipes"]:
        assert not recipe_violations(list(by_id[listed["id"]].ingredients), CAT, p.restrictions())
        assert listed["meals"] == ["dinner"]
    whole = json.dumps(claude.requests[0]).lower()
    assert not [w for w in ("rehavia", "73.5", "gluten", "vegetarian", "kashrut", "kosher") if w in whole]


def test_cost_of_a_plan():
    assert claude_planner.Answer({}, 1_000_000, 1_000_000).usd == pytest.approx(.60)


def test_claude_is_not_offered_last_weeks_recipes_when_others_are_enough(claude):
    last = {i for i in ids(weekly_plan(RECIPES, CAT, OPEN)).values()}
    claude.result = reply({})
    api._claude_week(replace(OPEN, last_week=tuple(last)))
    sent = claude.requests[0]["messages"][0]["content"]
    assert not last & {r["id"] for r in json.loads(sent)["recipes"]} and "last" not in sent


def test_a_meal_with_few_other_recipes_still_offers_last_weeks(claude):
    breakfasts = tuple(r.id for r in RECIPES if "breakfast" in r.meals)
    claude.result = reply({})
    api._claude_week(replace(OPEN, last_week=breakfasts))
    sent = json.loads(claude.requests[0]["messages"][0]["content"])["recipes"]
    assert {r["id"] for r in sent if "breakfast" in r["meals"]} == set(breakfasts)
