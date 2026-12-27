"""MANAger backend: the HTTP API the Streamlit frontend talks to.

    uvicorn api:app --port 8000      (from backend/)

Sign-in stays with Neon Auth. The token returned at sign-in carries Neon Auth's
session cookies; every request is verified with Neon Auth, so a user id is never
taken from input. Keep this service on the private network.
"""
from __future__ import annotations

import base64
import binascii
import json
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import date
from pathlib import Path
from typing import List, Optional

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from manager import profile as p
from manager import profile_store, shopping
from manager.auth import MIN_PASSWORD, AuthClient, AuthConfigurationError, AuthError, User
from manager.catalogue import load_catalogue
from manager.neon_services import load_env
from manager.planner import DAYS, allowed_recipes, recipe_affinities, weekly_plan
from manager.portions import portion
from manager.recipes import load_recipes, nutrition
from manager.targets import daily_targets



@asynccontextmanager
async def lifespan(app: FastAPI):
    load_env()  # local env files; on Railway the variables are already set
    yield


app = FastAPI(title="MANAger API", lifespan=lifespan)

CHAIN_NAMES = {"shufersal": "Shufersal", "rami_levy": "Rami Levy", "osher_ad": "Osher Ad"}
ALLERGEN_ORDER = ("gluten", "dairy", "nuts", "eggs", "soy")
DATABASE_PROBLEM = "Could not reach the database."
TASTES_PER_ROUND = 6
DEMO_PRICE_FILE = Path(__file__).resolve().parent / "data" / "test_prices.json"
DEMO_PROFILE = p.Profile(
    age=23, height_cm=170, weight_kg=65.5, sex="female", training_per_week=2,
    goal="maintain", meals=("dinner",), style="healthy", liked=("chickpeas_can",),
    kosher=True, current_weekly_spend=220, target_weekly_budget=180, people=1,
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
    kosher: bool = False
    current_weekly_spend: Optional[float] = None
    target_weekly_budget: Optional[float] = None
    flexibility_percent: Optional[int] = 0
    people: Optional[int] = None


class RecipeVoteIn(BaseModel):
    vote: p.TasteVote


class DemoVotesIn(BaseModel):
    votes: dict[str, p.TasteVote] = Field(max_length=TASTES_PER_ROUND)


def _auth_client() -> AuthClient:
    try:
        return AuthClient()
    except AuthConfigurationError as error:
        raise HTTPException(503, str(error)) from error


def _token(client: AuthClient) -> str:
    return base64.urlsafe_b64encode(json.dumps(dict(client.session.cookies)).encode()).decode()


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
    client = _auth_client()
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
        "flexibility_percent": p.FLEXIBILITY_PERCENT,
        "allergens": ALLERGEN_ORDER,
        "foods": [
            {"id": i.id, "name": i.name_en, "name_he": i.name_he, "pantry_staple": i.pantry_staple}
            for i in load_catalogue().values()
        ],
        "min_password": MIN_PASSWORD,
    }


@app.post("/auth/sign-up")
def sign_up(body: SignUp) -> dict:
    try:
        client = _auth_client()
        return _session(client, client.sign_up(body.name, body.email, body.password))
    except AuthError as error:
        raise HTTPException(400, str(error))


@app.post("/auth/sign-in")
def sign_in(body: SignIn) -> dict:
    try:
        client = _auth_client()
        return _session(client, client.sign_in(body.email, body.password))
    except AuthError as error:
        raise HTTPException(400, str(error))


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
    if errors:
        raise HTTPException(422, {"errors": errors})
    try:
        profile = profile_store.save_profile(session[1].id, profile)
    except Exception:
        raise HTTPException(503, DATABASE_PROBLEM)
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
    return _build_plan(_complete_profile(session[1]), shopping.load_prices())


def _taste_candidates(profile: p.Profile, catalogue: dict, recipes: list) -> list:
    meals = set(profile.meals)
    return [recipe for recipe in allowed_recipes(recipes, catalogue, profile) if meals.intersection(recipe.meals)]


def _taste_deck(profile: p.Profile, *, review: bool = False) -> dict:
    catalogue = load_catalogue()
    recipes = load_recipes(catalogue)
    scores = recipe_affinities(recipes, catalogue, profile)
    eligible = _taste_candidates(profile, catalogue, recipes)
    candidates = eligible if review else [recipe for recipe in eligible if recipe.id not in profile.recipe_votes]
    liked = set(profile.liked)
    ordered = sorted(candidates, key=lambda recipe: (
        -scores[recipe.id], -len(liked.intersection(recipe.ingredients)), recipe.id
    ))
    return {
        "eligible": len(eligible),
        "recipes": [
            {
                "id": recipe.id, "name": recipe.name, "name_he": recipe.name_he,
                "minutes": recipe.minutes, "meals": recipe.meals, "is_test_data": recipe.is_test_data,
                "vote": profile.recipe_votes.get(recipe.id),
                "ingredients": [
                    {"name": catalogue[item].name_en, "name_he": catalogue[item].name_he}
                    for item in recipe.ingredients if not catalogue[item].pantry_staple
                ],
            }
            for recipe in ordered[:TASTES_PER_ROUND]
        ],
    }


@app.get("/recipe-tastes")
def get_recipe_tastes(review: bool = False, session: tuple = Depends(signed_in)) -> dict:
    return _taste_deck(_complete_profile(session[1]), review=review)


@app.put("/recipe-tastes/{recipe_id}")
def put_recipe_taste(recipe_id: str, body: RecipeVoteIn, session: tuple = Depends(signed_in)) -> dict:
    user = session[1]
    profile = _complete_profile(user)
    catalogue = load_catalogue()
    if not any(recipe.id == recipe_id for recipe in _taste_candidates(profile, catalogue, load_recipes(catalogue))):
        raise HTTPException(404, "This recipe is not available for your profile.")
    try:
        saved = profile_store.save_recipe_vote(user.id, recipe_id, body.vote)
    except Exception:
        raise HTTPException(503, DATABASE_PROBLEM)
    if not saved:
        raise HTTPException(409, "Complete your profile first.")
    return {"recipe_id": recipe_id, "vote": body.vote}


@app.get("/demo/plan")
def demo_plan() -> dict:
    """Return a fixed example. The public route never reads or writes an account."""
    return _build_plan(DEMO_PROFILE, _demo_prices())


@app.get("/demo/tastes")
def demo_tastes() -> dict:
    return _taste_deck(DEMO_PROFILE)


@app.post("/demo/plan")
def personalized_demo_plan(body: DemoVotesIn) -> dict:
    allowed = {recipe["id"] for recipe in _taste_deck(DEMO_PROFILE)["recipes"]}
    if not body.votes.keys() <= allowed:
        raise HTTPException(422, "Some choices are not part of the sample recipes.")
    return _build_plan(replace(DEMO_PROFILE, recipe_votes=body.votes), _demo_prices())


def _demo_prices() -> shopping.Prices:
    prices = shopping.load_prices(DEMO_PRICE_FILE)
    if not prices.is_test_data:
        raise HTTPException(503, "The sample week is not available.")
    return prices


def _build_plan(profile: p.Profile, prices: shopping.Prices) -> dict:
    catalogue = load_catalogue()
    targets = daily_targets(profile)
    servings, days = [], []
    for day_name, day in zip(DAYS, weekly_plan(load_recipes(catalogue), catalogue, profile)):
        kcal = protein = 0.0
        meals = []
        for meal, recipe in day.items():
            if recipe is None:
                meals.append({"meal": meal, "recipe": None})
                continue
            quantities = portion(recipe, meal, targets.kcal, catalogue)
            servings.append(quantities)
            n = nutrition(quantities, catalogue)
            kcal, protein = kcal + n.kcal, protein + n.protein
            meals.append({"meal": meal, "recipe": {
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
                **n._asdict(),
            }})
        days.append({"day": day_name, "meals": meals, "kcal": kcal, "protein": protein})
    return {
        "targets": targets._asdict(),
        "days": days,
        "shopping": _shopping(servings, profile, catalogue, prices),
    }


def _shopping(servings: list, profile: p.Profile, catalogue: dict, prices: shopping.Prices) -> dict:
    items = shopping.shopping_list(servings, profile.people, catalogue)
    result = shopping.compare(items, prices)
    cheapest = min(result.totals.values())
    ceiling = profile.budget_ceiling()
    return {
        "is_test_data": prices.is_test_data,
        "price_date": prices.price_date.isoformat(),
        "stale": shopping.is_stale(prices, date.today()),
        "unknown": [catalogue[i].name_en for i in result.unknown],
        "unknown_he": [catalogue[i].name_he for i in result.unknown],
        "chains": [
            {"id": c, "name": CHAIN_NAMES[c], "total": total} for c, total in result.totals.items()
        ],
        "baseline": result.baseline,
        "saving": result.saving,
        "saving_percent": round(100 * result.saving / result.baseline, 1) if result.baseline else None,
        "budget_ceiling": ceiling,
        "over_budget": cheapest > ceiling,
        "items": [
            {
                "id": item.ingredient_id,
                "name": catalogue[item.ingredient_id].name_en,
                "name_he": catalogue[item.ingredient_id].name_he,
                "category": catalogue[item.ingredient_id].category,
                "packages": item.packages,
                "package_size": catalogue[item.ingredient_id].package_size,
                "unit": catalogue[item.ingredient_id].package_unit,
                "needed": item.needed,
                "prices": {
                    c: None if item.ingredient_id in result.unknown
                    else shopping.price_of(item, c, prices)
                    for c in result.totals
                },
            }
            for item in items
        ],
    }
