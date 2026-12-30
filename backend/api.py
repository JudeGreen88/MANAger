"""ManaGer backend: the HTTP API the Streamlit frontend talks to.

    uvicorn api:app --port 8000      (from backend/)

Sign-in stays with Neon Auth. The token returned at sign-in carries Neon Auth's
session cookies; every request is verified with Neon Auth, so a user id is never
taken from input. Keep this service on the private network.
"""
from __future__ import annotations

import base64
import binascii
import json
import random
from collections import Counter
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import date
from functools import lru_cache
from typing import List, Optional

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel

from manager import profile as p
from manager import claude_planner, profile_store, shopping
from manager.auth import MIN_PASSWORD, AuthClient, AuthError, User
from manager.catalogue import load_catalogue
from manager.locations import neighbourhoods
from manager.neon_services import load_env
from manager.planner import (DAYS, Week, allowed_recipes, apply_choices, apply_swaps, bases, slot, swap_options,
                             weekly_plan)
from manager.portions import portion
from manager.product_map import by_ingredient, load_map
from manager.recipes import load_recipes, nutrition
from manager.targets import daily_targets



@asynccontextmanager
async def lifespan(app: FastAPI):
    load_env()  # local env files; on Railway the variables are already set
    yield


app = FastAPI(title="ManaGer API", lifespan=lifespan)

CHAIN_NAMES = {"shufersal": "Shufersal", "rami_levy": "Rami Levy", "osher_ad": "Osher Ad"}
ALLERGEN_ORDER = ("gluten", "dairy", "nuts", "eggs", "soy", "fish", "sesame")
DATABASE_PROBLEM = "Could not reach the database."
SWAP_OPTIONS = 3  # suggestions shown at a time
# Weeks saved without their meals (Profile.week) are planned again on every visit. They leave out the recipes added
# since, or the week would change after the user bought the food. Add new recipes here while such profiles exist.
ADDED_SINCE = frozenset({
    "beef_bolognese", "beef_rice_vegetables", "beef_patties_pita",
    "rice_cakes_tahini_banana", "rice_cakes_crushed_chickpeas", "bean_corn_salad",
    "chickpeas_broccoli_rice", "tofu_sweet_tomato_rice", "peanut_vegetable_rice",
    "tomato_rice_chickpeas_olives", "bean_carrot_soup",
})
DEMO_PROFILE = p.Profile(
    age=23, height_cm=170, weight_kg=65.5, sex="female", training_per_week=2,
    goal="maintain", meals=("dinner",), style="healthy",
    liked=("ground_beef", "chicken_breast", "eggs", "pasta"), repeats=0,
    kashrut="keep", current_weekly_spend=220, target_weekly_budget=180, people=1,
)


class SignIn(BaseModel):
    email: str
    password: str


class SignUp(SignIn):
    name: str


class ProfileIn(BaseModel):
    age: Optional[int] = None
    height_cm: Optional[int] = None
    weight_kg: Optional[float] = None
    sex: Optional[str] = None
    training_per_week: Optional[int] = None
    training_types: List[str] = []
    goal: Optional[str] = None
    liked: List[str] = []
    disliked: List[str] = []
    meals: List[str] = []
    style: Optional[str] = None
    allergens: List[str] = []
    diet: Optional[str] = "none"
    kashrut: Optional[str] = None
    current_weekly_spend: Optional[float] = None
    target_weekly_budget: Optional[float] = None
    flexibility_percent: Optional[int] = 0
    people: Optional[int] = None
    neighbourhood: Optional[str] = None


class SwapIn(BaseModel):
    day: str
    meal: str
    recipe_id: Optional[str] = None  # None brings the planned meal back


class CheckedIn(BaseModel):
    items: List[str]  # every ingredient that is checked off, not only the last one


def _token(client: AuthClient) -> str:
    # "session_data" is Neon Auth's short copy of the session. Without it the token fits in a browser cookie.
    cookies = {k: v for k, v in dict(client.session.cookies).items() if not k.endswith("session_data")}
    return base64.urlsafe_b64encode(json.dumps(cookies).encode()).decode()


def signed_in(authorization: str = Header("")) -> tuple:
    """(client, user) for a valid session token, otherwise 401."""
    expired = HTTPException(401, "Your session has ended. Sign in again.")
    scheme, _, token = authorization.partition(" ")
    if scheme != "Bearer" or not token:
        raise expired
    try:
        cookies = json.loads(base64.urlsafe_b64decode(token.encode()))
    except (binascii.Error, ValueError):
        raise expired
    if not isinstance(cookies, dict) or not all(isinstance(v, str) for v in cookies.values()):
        raise expired
    client = AuthClient()
    client.session.cookies.update(cookies)
    try:
        user = client.current_user()
    except AuthError as error:
        raise HTTPException(503, str(error))
    if user is None:
        raise expired
    return client, user


def _session(client: AuthClient, user: User) -> dict:
    return {"token": _token(client), "user": user._asdict()}


def _load(user: User) -> Optional[p.Profile]:
    try:
        return profile_store.load_profile(user.id)
    except Exception:  # never show database details to the caller
        raise HTTPException(503, DATABASE_PROBLEM)


def _save(user: User, profile: p.Profile) -> None:
    try:
        profile_store.save_profile(user.id, profile)
    except Exception:
        raise HTTPException(503, DATABASE_PROBLEM)


def _complete_profile(user: User) -> p.Profile:
    profile = _load(user)
    if profile is None or profile.errors():
        raise HTTPException(409, "Complete your profile first.")
    return profile


def _profile_response(profile: Optional[p.Profile]) -> dict:
    if profile is None or profile.errors():
        return {"profile": profile.to_dict() if profile else None, "summary": None}
    summary = daily_targets(profile)._asdict()
    summary["budget_ceiling"] = profile.budget_ceiling()
    return {"profile": profile.to_dict(), "summary": summary}


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/options")
def options() -> dict:
    """Everything the questionnaire needs to draw itself."""
    return {
        "numbers": p.NUMBERS,
        "sexes": p.SEXES,
        "training_types": p.TRAINING_TYPES,
        "goals": p.GOALS,
        "styles": p.STYLES,
        "meals": p.MEALS,
        "diets": p.DIETS,
        "kashrut": p.KASHRUT_ANSWERS,
        "flexibility_percent": p.FLEXIBILITY_PERCENT,
        "allergens": ALLERGEN_ORDER,
        "foods": [
            {"id": i.id, "name": i.name_en, "name_he": i.name_he, "pantry_staple": i.pantry_staple}
            for i in load_catalogue().values()
        ],
        "neighbourhoods": [
            {"id": n.id, "name": n.name, "name_he": n.name_he} for n in neighbourhoods().values()
        ],
        "min_password": MIN_PASSWORD,
    }


@app.post("/auth/sign-up")
def sign_up(body: SignUp) -> dict:
    try:
        client = AuthClient()
        return _session(client, client.sign_up(body.name, body.email, body.password))
    except AuthError as error:
        raise HTTPException(400, str(error))


@app.post("/auth/sign-in")
def sign_in(body: SignIn) -> dict:
    try:
        client = AuthClient()
        return _session(client, client.sign_in(body.email, body.password))
    except AuthError as error:
        raise HTTPException(400, str(error))


@app.get("/auth/user")
def signed_in_user(session: tuple = Depends(signed_in)) -> dict:
    """Who a saved token belongs to, or 401 when it has ended."""
    return session[1]._asdict()


@app.post("/auth/sign-out")
def sign_out(session: tuple = Depends(signed_in)) -> dict:
    try:
        session[0].sign_out()
    except AuthError as error:
        raise HTTPException(503, str(error))
    return {}


@app.get("/profile")
def get_profile(session: tuple = Depends(signed_in)) -> dict:
    return _profile_response(_load(session[1]))


@app.put("/profile")
def put_profile(body: ProfileIn, session: tuple = Depends(signed_in)) -> dict:
    profile = p.Profile.from_dict(body.model_dump())
    errors = profile.errors()
    if profile.neighbourhood is None:  # profiles saved before this question stay valid
        errors.append("Neighbourhood: choose one of the options.")
    if errors:
        raise HTTPException(422, {"errors": errors})
    saved = _load(session[1])
    if saved is not None:
        profile = replace(profile, last_week=saved.last_week)
        if replace(saved, swaps={}, claude_week={}, brought_back=(), repeats=None, mixed=2, week={}, checked={}) == profile:
            profile = saved  # nothing changed, so the week and the swapped meals stay
    if not profile.claude_week and not profile.swaps:
        before, profile = profile, _choose_week(profile)
        if before.checked and _weeks(before, load_catalogue()) != _weeks(profile, load_catalogue()):
            profile = replace(profile, checked={})  # another week: nothing on its list was bought yet
    _save(session[1], profile)
    return _profile_response(profile)


@app.delete("/profile")
def delete_profile(session: tuple = Depends(signed_in)) -> dict:
    try:
        profile_store.delete_profile(session[1].id)
    except Exception:
        raise HTTPException(503, DATABASE_PROBLEM)
    return {}


@app.get("/plan")
def get_plan(session: tuple = Depends(signed_in)) -> dict:
    """The week, the shopping list and the chain ranking, all calculated here."""
    return _build_plan(_complete_profile(session[1]))


@app.post("/plan/next")
def next_week(session: tuple = Depends(signed_in)) -> dict:
    """A new week from the same answers that avoids the recipes of the current one."""
    profile = _complete_profile(session[1])
    _, week = _weeks(profile, load_catalogue())
    eaten = tuple(sorted({recipe.id for day in week for recipe in day.values() if recipe}))
    profile = _choose_week(replace(profile, last_week=eaten, swaps={}, checked={}))
    _save(session[1], profile)
    return _build_plan(profile)


@app.get("/plan/swap")
def get_swap_options(day: str, meal: str, skip: int = 0, session: tuple = Depends(signed_in)) -> dict:
    """Recipes that could replace one meal, with what each does to the basket."""
    profile = _complete_profile(session[1])
    catalogue = load_catalogue()
    _, week, options = _swap_state(profile, catalogue, day, meal)
    skip = max(skip, 0)
    kcal = daily_targets(profile).kcal
    now = _basket(week, profile, catalogue)
    found = []
    for recipe in options[skip:skip + SWAP_OPTIONS]:
        changed = [{**planned, meal: recipe} if name == day else planned for name, planned in zip(DAYS, week)]
        basket = _basket(changed, profile, catalogue)
        total = min(basket.totals.values())
        found.append({
            **_recipe_card(recipe, portion(recipe, meal, kcal, catalogue), catalogue),
            "price_change": round(total - min(now.totals.values()), 2),
            "partial": set(basket.unknown) != set(now.unknown),
            "over_budget": total > profile.budget_ceiling(),
        })
    return {"options": found, "more": len(options) > skip + SWAP_OPTIONS}


@app.put("/plan/swap")
def put_swap(body: SwapIn, session: tuple = Depends(signed_in)) -> dict:
    """Replace one meal, or bring the planned one back, and return the new plan."""
    profile = _complete_profile(session[1])
    planned, _, options = _swap_state(profile, load_catalogue(), body.day, body.meal)
    swaps = {k: v for k, v in profile.swaps.items() if k != slot(body.day, body.meal)}
    original = planned[DAYS.index(body.day)][body.meal]
    if body.recipe_id is not None and body.recipe_id != (original and original.id):
        if body.recipe_id not in {r.id for r in options}:
            raise HTTPException(422, "This recipe cannot be used for this meal.")
        swaps[slot(body.day, body.meal)] = body.recipe_id
    profile = replace(profile, swaps=swaps)
    to_buy = _to_buy(_shopping_items(profile))  # an amount that changed has to be checked off again
    profile = replace(profile, checked={i: q for i, q in profile.checked.items() if to_buy.get(i) == q})
    _save(session[1], profile)
    return _build_plan(profile)


@app.put("/plan/checked")
def put_checked(body: CheckedIn, session: tuple = Depends(signed_in)) -> dict:
    """Save which items of the shopping list are checked off (US11)."""
    profile = _complete_profile(session[1])
    to_buy = _to_buy(_shopping_items(profile))
    _save(session[1], replace(profile, checked={i: to_buy[i] for i in body.items if i in to_buy}))
    return {}


@app.get("/demo/plan")
def demo_plan() -> dict:
    """A fixed example profile with the same real prices. Never reads or writes an account."""
    return _build_plan(DEMO_PROFILE)


def _weeks(profile: p.Profile, catalogue: dict) -> tuple:
    """(the week as planned, the week with the user's swaps)"""
    recipes = load_recipes(catalogue)
    known = recipes
    if profile.repeats is None and not profile.week:
        known = [r for r in recipes if r.id not in ADDED_SINCE]
    planned = weekly_plan(known, catalogue, profile, profile.claude_week)
    planned = apply_choices(planned, profile.week, recipes, catalogue, profile)
    return planned, apply_swaps(planned, recipes, catalogue, profile)


def _choose_week(profile: p.Profile) -> p.Profile:
    """The profile with a new week, as varied as the budget allows, with as many of Claude's choices as fit in it."""
    clean = replace(profile, claude_week={}, brought_back=(), repeats=0, mixed=2, week={})
    by_claude = _claude_week(clean)
    return _keep_choices(_find_week(clean, by_claude), by_claude)


def _find_week(varied: p.Profile, by_claude: dict) -> p.Profile:
    """Claude's week or the code's, within the budget ceiling if possible (rule 7).

    If a week without repeats is over the budget ceiling, code tries, until a week fits:
    1. to replace meals by others that make the basket cheaper, still without repeats (_cheaper_week);
    2. the same with last week's recipes, one at a time, so no more of them return than it takes;
    3. to repeat as few meals as it takes, one more at a time, first by price and then by the planner's own rules;
    4. the rule of before (any recipe up to twice), which sometimes finds a cheaper basket;
    5. to bring back last week's recipes one by one, the one that saves most first, with the rules of 3 and then of 4.
    If still no week fits, repeats would not help: the cheapest week of 1 stays, with at most a third of its meals from
    last week, and the app says it is over the budget.
    The week is saved meal by meal, so that new recipes or rules never change it.
    """
    catalogue = load_catalogue()
    recipes = load_recipes(catalogue)
    by_id = {r.id: r for r in recipes}

    def planned(rules: p.Profile, known: list = recipes) -> p.Profile:
        week = weekly_plan(known, catalogue, rules, rules.claude_week)
        return replace(rules, week={slot(name, meal): recipe.id for name, day in zip(DAYS, week)
                                    for meal, recipe in day.items() if recipe})

    def cost(candidate: p.Profile) -> float:
        week = [{meal: by_id.get(candidate.week.get(slot(name, meal))) for meal in varied.meals} for name in DAYS]
        return min(_basket(week, candidate, catalogue).totals.values())

    def fits(candidate: p.Profile) -> bool:
        return cost(candidate) <= varied.budget_ceiling()

    own = planned(varied)
    starts = [planned(replace(varied, claude_week=by_claude)), own] if by_claude else [own]
    if fits(starts[0]):
        return starts[0]
    cheaper = []
    for start in starts:
        cheaper.append(_cheaper_week(start))
        if fits(cheaper[-1]):
            return cheaper[-1]
    meals = len(DAYS) * len(varied.meals)
    if varied.last_week:
        cheaper = [_cheaper_week(week, returning=meals // 3) for week in cheaper]
    repeated = min(cheaper, key=cost)
    if varied.last_week:
        repeated = _cheaper_week(repeated, returning=meals)
        if fits(repeated):
            return repeated
    for repeats in range(1, meals // 2 + 1):
        repeated = _cheaper_week(replace(repeated, repeats=repeats), returning=meals, tries=0)
        if fits(repeated):
            return repeated
    # What giving up a rule is worth, in repeated meals: the same base two days in a row is the worst.
    loss = {2: 0, 1: 1, 0: 5}
    for repeats, mixed in sorted(((n, mixed) for n in range(meals // 2 + 1) for mixed in loss),
                                 key=lambda option: (option[0] + loss[option[1]], -option[1])):
        week = planned(replace(varied, repeats=repeats, mixed=mixed))
        if fits(week):
            return week
    rule_of_before = replace(varied, repeats=None)
    # Also without the newer recipes: it counts ingredients, not shekels, so it may pick one that costs more.
    older = [r for r in recipes if r.id not in ADDED_SINCE]
    before = [(rule_of_before, recipes), (rule_of_before, older)]
    for rules, known in before:
        week = planned(rules, known)
        if fits(week):
            return week
    for rules, known in [(replace(varied, repeats=repeats, mixed=mixed), recipes), *before]:
        while rules.avoided():
            rules = min((planned(replace(rules, brought_back=(*rules.brought_back, recipe_id)), known)
                         for recipe_id in sorted(rules.avoided())), key=cost)
            if fits(rules):
                return rules
    return min(cheaper, key=cost)


def _keep_choices(profile: p.Profile, by_claude: dict) -> p.Profile:
    """The week with Claude's choices put back one by one, where the budget and the variety stay as good.

    A tight budget can lead to a week the code built alone. A choice that is planned on another day changes places with
    the meal of that day; any other choice replaces the meal.
    """
    catalogue = load_catalogue()
    by_id = {r.id: r for r in load_recipes(catalogue)}
    last_week = frozenset(profile.last_week)

    def cost(week: dict) -> float:
        days = [{meal: by_id.get(week.get(slot(name, meal))) for meal in profile.meals} for name in DAYS]
        return min(_basket(days, profile, catalogue).totals.values())

    def flaws(week: dict) -> tuple:
        """Repeated meals, the same base two days in a row, the same recipe twice a day, meals of last week."""
        days = [[week.get(slot(name, meal)) for meal in profile.meals] for name in DAYS]
        return (len(week) - len(set(week.values())),
                sum(bool(a and b and bases(by_id[a]) & bases(by_id[b]))
                    for day, following in zip(days, days[1:]) for a, b in zip(day, following)),
                sum(len(day) - len(set(day)) for day in days),
                sum(recipe_id in last_week for recipe_id in week.values()))

    week = dict(profile.week)
    limit, allowed = max(cost(week), profile.budget_ceiling()), flaws(week)
    changed = True
    while changed:
        changed = False
        for place, recipe_id in by_claude.items():
            if week.get(place) == recipe_id:
                continue
            meal = place.split(":")[1]
            options = [{**week, place: recipe_id}]
            options += [{**week, place: recipe_id, other: week[place]} for other in week
                        if week[other] == recipe_id and other.endswith(":" + meal) and by_claude.get(other) != recipe_id]
            for option in options:
                if all(new <= old for new, old in zip(flaws(option), allowed)) and cost(option) <= limit:
                    week, changed = option, True
                    break
    kept = {place: recipe_id for place, recipe_id in by_claude.items() if week.get(place) == recipe_id}
    return replace(profile, week=week, claude_week=kept)


def _cheaper_week(profile: p.Profile, returning: int = 0, tries: int = 40) -> p.Profile:
    """The profile with a cheaper week: one meal at a time is replaced, the change that saves most first,
    until the week is within the budget ceiling or no change saves anything.

    One change at a time can get stuck above a week that fits, so then a few meals are changed at random and the search
    goes on from there, up to `tries` times. The random numbers are the same every time, and so is the result.

    A replacement passes the same filters, is not in this week (except `profile.repeats` meals), and does not put the same base (pasta, rice, bread...)
    on the same meal two days in a row. At most `returning` meals of the week come from last week, or as many as already do.
    The planner counts new ingredients; this counts shekels.
    """
    catalogue = load_catalogue()
    recipes = allowed_recipes(load_recipes(catalogue), catalogue, profile)
    by_id = {r.id: r for r in recipes}
    kcal, products, prices = daily_targets(profile).kcal, by_ingredient(load_map()), _prices(profile)
    servings = {(r.id, meal): portion(r, meal, kcal, catalogue) for r in recipes for meal in r.meals}
    last_week = frozenset(profile.last_week)
    nothing = (0.0,) * len(shopping.CHAINS)

    @lru_cache(maxsize=None)
    def price(ingredient_id: str, quantity: float) -> tuple:
        """Shekels per chain for one line of the shopping list; nothing if it is not bought or a price is unknown."""
        items = shopping.shopping_list([{ingredient_id: quantity}], profile.people, catalogue, products)
        each = [shopping.price_of(item, chain, prices) for item in items for chain in shopping.CHAINS]
        return nothing if not each or None in each else tuple(each)

    def needs(week: dict) -> Counter:
        total = Counter()
        for place, recipe_id in week.items():
            total.update(servings[recipe_id, place.split(":")[1]])
        return total

    def changes(week: dict) -> list:
        """The (place, recipe id) pairs that may replace a meal of the week."""
        count = Counter(week.values())
        used = set(count)
        if len(week) - len(count) < (profile.repeats or 0):
            used = {recipe_id for recipe_id, times in count.items() if times > 1}
        returned = sum(recipe_id in last_week for recipe_id in week.values())
        found = []
        for place in week:
            day, meal = place.split(":")
            index = DAYS.index(day)
            near = [week.get(slot(DAYS[i], meal)) for i in (index - 1, index + 1) if 0 <= i < len(DAYS)]
            taken = {base for recipe_id in near if recipe_id for base in bases(by_id[recipe_id])}
            close = {*near, *(week.get(slot(day, other)) for other in profile.meals)}
            found += [(place, r.id) for r in recipes
                      if meal in r.meals and r.id not in used and r.id not in close and not bases(r) & taken
                      and (r.id not in last_week or returned - (week[place] in last_week) < returning)]
        return found

    def lowered(week: dict) -> tuple:
        """(total, week) after every single change that saves, the one that saves most first."""
        week = dict(week)
        needed = needs(week)
        totals = [sum(chain) for chain in zip(nothing, *(price(i, q) for i, q in needed.items()))]
        while min(totals) > profile.budget_ceiling():
            best = None
            for place, recipe_id in changes(week):
                meal = place.split(":")[1]
                old, new = servings[week[place], meal], servings[recipe_id, meal]
                changed = list(totals)
                for i in {**old, **new}:
                    before = needed[i]
                    after = before - old.get(i, 0) + new.get(i, 0)
                    if after != before:
                        changed = [t - x + y for t, x, y in zip(changed, price(i, before), price(i, after))]
                if best is None or min(changed) < min(best[0]) - .001:
                    best = changed, place, recipe_id
            if best is None or min(best[0]) > min(totals) - .01:
                break
            totals, place, recipe_id = best
            week[place] = recipe_id
            needed = needs(week)
        return min(totals), week

    # Some return when there are too few others.
    returning = max(returning, sum(recipe_id in last_week for recipe_id in profile.week.values()))
    total, week = lowered(profile.week)
    chance = random.Random(0)
    for _ in range(tries):
        if total <= profile.budget_ceiling():
            break
        other = dict(week)
        for _ in range(4):
            options = changes(other)
            if options:
                place, recipe_id = chance.choice(options)
                other[place] = recipe_id
        other_total, other = lowered(other)
        if other_total < total - .01:
            total, week = other_total, other
    kept = {place: recipe_id for place, recipe_id in profile.claude_week.items() if week.get(place) == recipe_id}
    back = last_week.intersection(week.values()) - set(profile.week.values())
    return replace(profile, week=week, claude_week=kept, brought_back=tuple(sorted(back.union(profile.brought_back))))


def _claude_week(profile: p.Profile) -> dict:
    """The meals Claude chose that pass every rule, or {} to let the code choose.

    Asked only when answers are saved or the user asks for the next week, so a week never changes by itself. A week over the
    budget ceiling is made cheaper by _choose_week (rule 7).
    """
    catalogue = load_catalogue()
    recipes = load_recipes(catalogue)
    answer = claude_planner.ask(recipes, catalogue, profile, _serving_costs(recipes, profile))
    if not answer.choices:
        return {}
    week = weekly_plan(recipes, catalogue, profile, answer.choices)
    return {slot(name, meal): recipe.id for name, day in zip(DAYS, week) for meal, recipe in day.items()
            if recipe and recipe.id == answer.choices.get(slot(name, meal))}


def _serving_costs(recipes: list, profile: p.Profile) -> dict:
    """Recipe id -> shekels of food in one serving, the average of the chains; None if a price is unknown."""
    catalogue, products, prices = load_catalogue(), by_ingredient(load_map()), _prices(profile).per_package

    def per_unit(ingredient_id: str) -> Optional[float]:
        each = [price / products[ingredient_id][c].package_size for c, price in prices.get(ingredient_id, {}).items()]
        return sum(each) / len(each) if each else None

    costs = {}
    for recipe in recipes:
        parts = [(per_unit(i), q) for i, q in recipe.ingredients.items() if not catalogue[i].pantry_staple]
        costs[recipe.id] = None if any(each is None for each, _ in parts) else round(
            sum(each * q for each, q in parts), 1)
    return costs


def _swap_state(profile: p.Profile, catalogue: dict, day: str, meal: str) -> tuple:
    if day not in DAYS or meal not in profile.meals:
        raise HTTPException(422, "This meal is not in your plan.")
    planned, week = _weeks(profile, catalogue)
    return planned, week, swap_options(week, load_recipes(catalogue), catalogue, profile, day, meal)


def _items(week: Week, profile: p.Profile, catalogue: dict) -> list:
    kcal = daily_targets(profile).kcal
    servings = [portion(r, meal, kcal, catalogue) for day in week for meal, r in day.items() if r]
    return shopping.shopping_list(servings, profile.people, catalogue, by_ingredient(load_map()))


def _basket(week: Week, profile: p.Profile, catalogue: dict) -> shopping.Comparison:
    return shopping.compare(_items(week, profile, catalogue), _prices(profile))


def _shopping_items(profile: p.Profile) -> list:
    catalogue = load_catalogue()
    return _items(_weeks(profile, catalogue)[1], profile, catalogue)


def _to_buy(items: list) -> dict:
    """Ingredient id -> packages (or kilograms) per chain. Rounded, so the order of the meals cannot change it."""
    return {item.ingredient_id: {c: None if n is None else round(n, 3) for c, n in item.packages.items()}
            for item in items}


def _prices(profile: p.Profile) -> shopping.Prices:
    return shopping.load_prices(home=neighbourhoods().get(profile.neighbourhood))


def _recipe_card(recipe, quantities: dict, catalogue: dict) -> dict:
    return {
        "id": recipe.id,
        "name": recipe.name,
        "name_he": recipe.name_he,
        "minutes": recipe.minutes,
        "steps": recipe.steps,
        "steps_he": recipe.steps_he,
        "ingredients": [
            {
                "name": catalogue[i].name_en,
                "name_he": catalogue[i].name_he,
                "quantity": q,
                "unit": catalogue[i].package_unit,
            }
            for i, q in quantities.items()
        ],
        **nutrition(quantities, catalogue)._asdict(),
    }


def _build_plan(profile: p.Profile) -> dict:
    catalogue = load_catalogue()
    targets = daily_targets(profile)
    servings, days = [], []
    planned, week = _weeks(profile, catalogue)
    recipe_ids = [recipe.id for day in planned for recipe in day.values() if recipe]
    allowed_to_repeat = profile.repeats or (profile.repeats is None and profile.week)  # only to fit the budget
    for day_name, day, original in zip(DAYS, week, planned):
        kcal = protein = 0.0
        meals = []
        for meal, recipe in day.items():
            if recipe is None:
                meals.append({"meal": meal, "recipe": None})
                continue
            quantities = portion(recipe, meal, targets.kcal, catalogue)
            servings.append(quantities)
            card = _recipe_card(recipe, quantities, catalogue)
            kcal, protein = kcal + card["kcal"], protein + card["protein"]
            meals.append({"meal": meal, "recipe": card, "swapped": recipe != original[meal],
                          "in_last_week": recipe.id in profile.last_week})
        days.append({"day": day_name, "meals": meals, "kcal": kcal, "protein": protein})
    return {
        "targets": targets._asdict(),
        "chosen_by_claude": bool(profile.claude_week),
        "brought_back_for_budget": bool(profile.brought_back),
        "repeats_for_budget": bool(allowed_to_repeat) and len(set(recipe_ids)) < len(recipe_ids),
        "days": days,
        "shopping": {**_shopping(servings, profile, catalogue), "not_covered": [
            meal for meal in p.MEALS if any(day.get(meal) is None for day in week)]},
    }


def _shopping(servings: list, profile: p.Profile, catalogue: dict) -> dict:
    prices = _prices(profile)
    products = by_ingredient(load_map())
    items = shopping.shopping_list(servings, profile.people, catalogue, products)
    to_buy = _to_buy(items)
    result = shopping.compare(items, prices)
    cheapest = min(result.totals.values())
    ceiling = profile.budget_ceiling()
    return {
        "unknown": [catalogue[i].name_en for i in result.unknown],
        "unknown_he": [catalogue[i].name_he for i in result.unknown],
        "chains": [
            {
                "id": c,
                "name": CHAIN_NAMES[c],
                "total": total,
                "branch": prices.branches[c].name,
                "branch_he": prices.branches[c].name_he,
                "city_he": prices.branches[c].city_he,
                "distance_km": prices.branches[c].distance_km,
                "file_date": prices.branches[c].file_date.isoformat(),
                "stale": prices.branches[c].is_stale(date.today()),
            }
            for c, total in result.totals.items()
        ],
        "baseline": result.baseline,
        "saving": result.saving,
        "saving_percent": round(100 * result.saving / result.baseline, 1) if result.baseline else None,
        "current_spend": profile.current_weekly_spend,
        "below_current_spend": round((profile.current_weekly_spend or 0) - cheapest, 2),
        "people": profile.people,
        "budget_ceiling": ceiling,
        "over_budget": cheapest > ceiling,
        "items": [
            {
                "id": item.ingredient_id,
                "name": catalogue[item.ingredient_id].name_en,
                "name_he": catalogue[item.ingredient_id].name_he,
                "category": catalogue[item.ingredient_id].category,
                "unit": catalogue[item.ingredient_id].package_unit,
                "needed": item.needed,
                "checked": profile.checked.get(item.ingredient_id) == to_buy[item.ingredient_id],
                "chains": {
                    c: {
                        "available": item.packages[c] is not None,
                        "sold_by_weight": products[item.ingredient_id][c].sold_by_weight,
                        "packages": item.packages[c],
                        "package_size": products[item.ingredient_id][c].package_size,
                        "price": None if item.ingredient_id in result.unknown
                        else shopping.price_of(item, c, prices),
                    }
                    for c in result.totals
                },
            }
            for item in items
        ],
    }
