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
from contextlib import asynccontextmanager
from datetime import date
from typing import List, Optional

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel

from manager import profile as p
from manager import profile_store, shopping
from manager.auth import MIN_PASSWORD, AuthClient, AuthError, User
from manager.catalogue import load_catalogue
from manager.neon_services import load_env
from manager.planner import DAYS, weekly_plan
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
DEMO_PROFILE = p.Profile(
    age=23, height_cm=170, weight_kg=65.5, sex="female", training_per_week=2,
    goal="maintain", meals=("dinner",), style="healthy", liked=("chickpeas_can",),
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
        profile_store.save_profile(session[1].id, profile)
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
    profile = _load(session[1])
    if profile is None or profile.errors():
        raise HTTPException(409, "Complete your profile first.")
    return _build_plan(profile)


@app.get("/demo/plan")
def demo_plan() -> dict:
    """A fixed example profile with the same real prices. Never reads or writes an account."""
    return _build_plan(DEMO_PROFILE)


def _build_plan(profile: p.Profile) -> dict:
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
        "shopping": _shopping(servings, profile, catalogue),
    }


def _shopping(servings: list, profile: p.Profile, catalogue: dict) -> dict:
    prices = shopping.load_prices()
    products = by_ingredient(load_map())
    items = shopping.shopping_list(servings, profile.people, catalogue, products)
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
                "file_date": prices.branches[c].file_date.isoformat(),
                "stale": prices.branches[c].is_stale(date.today()),
            }
            for c, total in result.totals.items()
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
                "unit": catalogue[item.ingredient_id].package_unit,
                "needed": item.needed,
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
