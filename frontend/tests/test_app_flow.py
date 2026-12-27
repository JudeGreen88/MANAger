"""The screens against the real backend API, offline with test data.

HTTP calls from the frontend are served in-process by FastAPI's test client;
Neon Auth and the database are faked.
"""
from dataclasses import replace
from pathlib import Path

import pytest
import requests
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

import api
from manager import auth, profile_store
from tests.test_auth import PASSWORD, FakeNeonAuth
from tests.test_profile import COMPLETE

APP = str(Path(__file__).resolve().parent.parent / "app.py")
FORM_NUMBERS = ("age", "height_cm", "weight_kg", "training_per_week",
                "current_weekly_spend", "target_weekly_budget", "people")


@pytest.fixture
def backend(monkeypatch):
    fake, db, client = FakeNeonAuth(), {}, TestClient(api.app)
    monkeypatch.setattr(auth, "require", lambda name: "https://example.test/db/auth")

    def new_session():  # its own cookie jar, the same test accounts
        session = FakeNeonAuth()
        session.users = fake.users
        return session

    def save(user_id, profile):
        previous = db.get(user_id)
        db[user_id] = replace(profile, recipe_votes=previous.recipe_votes if previous else {})
        return db[user_id]

    def save_vote(user_id, recipe_id, vote):
        if user_id not in db:
            return False
        profile = db[user_id]
        db[user_id] = replace(profile, recipe_votes={**profile.recipe_votes, recipe_id: vote})
        return True

    monkeypatch.setattr(auth.requests, "Session", new_session)
    monkeypatch.setattr(profile_store, "load_profile", db.get)
    monkeypatch.setattr(profile_store, "save_profile", save)
    monkeypatch.setattr(profile_store, "save_recipe_vote", save_vote)
    monkeypatch.setattr(profile_store, "delete_profile", db.pop)
    monkeypatch.setattr(requests, "request",
                        lambda method, url, json=None, headers=None, timeout=None:
                        client.request(method, url, json=json, headers=headers))
    return client, db


def click(app, label):
    return next(b for b in app.button if b.label == label).click().run()


def start():
    app = AppTest.from_file(APP, default_timeout=30)
    app.query_params["view"] = "signin"
    return app.run()


def create_account(app):
    app.radio[0].set_value("Create account").run()
    for field, value in zip(app.text_input, ["Test data", "a@example.test", PASSWORD]):
        field.input(value)
    return app.button[0].click().run()


def test_sign_up_sign_out_wrong_password(backend):
    app = create_account(start())
    assert app.text[0].value == "Signed in as Test data (a@example.test)"
    click(app, "Sign out")
    assert "user" not in app.session_state and "token" not in app.session_state
    app.text_input[0].input("a@example.test")
    app.text_input[1].input("wrong-test-data")
    app.button[0].click().run()
    assert app.error[0].value == "Error: Invalid email or password"


def test_empty_form_shows_errors_and_saves_nothing(backend):
    app = create_account(start())
    click(app, "Save my profile")
    assert "Age: enter a number" in app.error[0].value and not backend[1]


def test_fill_save_edit_and_delete(backend):
    db = backend[1]
    app = create_account(start())
    for name in FORM_NUMBERS:
        app.number_input(key=f"q_{name}").set_value(getattr(COMPLETE, name))
    for name in ("sex", "goal", "style", "diet", "flexibility_percent"):
        app.radio(key=f"q_{name}").set_value(getattr(COMPLETE, name))
    for name in ("training_types", "liked", "disliked", "meals", "allergens"):
        app.multiselect(key=f"q_{name}").set_value(list(getattr(COMPLETE, name)))
    app.checkbox(key="q_kosher").check()
    click(app, "Save my profile")
    assert db["test-id"] == COMPLETE
    assert app.session_state["taste_active"]
    recipe_id = app.session_state["taste_round"]["deck"]["recipes"][0]["id"]
    click(app, "I like it")
    assert db["test-id"].recipe_votes == {recipe_id: "like"}
    click(app, "See the weekly plan")
    assert any("Weekly budget ceiling: ₪275" in t.value for t in app.text)
    assert any("about 1980 kcal" in t.value for t in app.text)
    assert not app.exception and [h.value for h in app.header] == ["Your week", "Shopping and prices"]
    assert "Test data" in app.warning[0].value
    assert {"Sunday", "Saturday"} <= {s.value for s in app.subheader}
    click(app, "Change my answers")
    assert app.number_input(key="q_age").value == 23
    click(app, "Save my profile")
    assert db["test-id"].recipe_votes == {recipe_id: "like"}
    click(app, "Delete my profile")
    assert not db


@pytest.mark.parametrize("header", ["", "Bearer nonsense", "Bearer e30="])
def test_api_refuses_requests_without_a_session(backend, header):
    client = backend[0]
    for method, path in (("GET", "/profile"), ("GET", "/plan"), ("DELETE", "/profile")):
        assert client.request(method, path, headers={"Authorization": header}).status_code == 401
    assert client.get("/recipe-tastes", headers={"Authorization": header}).status_code == 401
    assert client.put("/recipe-tastes/chickpea_rice", json={"vote": "like"},
                      headers={"Authorization": header}).status_code == 401


def test_ended_session_returns_to_sign_in(backend):
    app = create_account(start())
    app.session_state["token"] = "e30="
    del app.session_state["saved"]
    app.run()
    assert "user" not in app.session_state
    assert app.error[0].value == "Error: Your session has ended. Sign in again."


def test_hebrew_plan_uses_translated_recipes_and_shopping(backend):
    backend[1]["test-id"] = COMPLETE
    app = AppTest.from_file(APP, default_timeout=30)
    app.query_params["lang"] = "he"
    app.query_params["view"] = "signin"
    create_account(app.run())

    assert not app.exception
    assert [tab.label for tab in app.tabs] == ["תפריט שבועי", "קניות", "פרופיל"]
    assert any("ארוחת" in recipe.label for recipe in app.expander)
    assert any("גרם" in item.label for item in app.checkbox)
    assert any("מבשלים" in element.value for element in app.markdown)

    app.selectbox(key="ui_language").set_value("en").run()
    assert [tab.label for tab in app.tabs] == ["Weekly plan", "Shopping", "Profile"]


def test_sample_week_can_be_explored_without_an_account(backend):
    client, db = backend
    app = AppTest.from_file(APP, default_timeout=30).run()
    click(app, "Explore a sample week")

    assert not app.exception
    assert "user" not in app.session_state and not db
    assert [tab.label for tab in app.tabs] == ["Weekly plan", "Compare prices", "Shopping list"]
    assert len(app.expander) == 7
    app.checkbox[0].check().run()
    assert app.checkbox[0].value
    assert client.get("/plan").status_code == 401

    click(app, "Create my meal plan")
    assert app.radio(key="account_mode").value == "Create account"


def test_home_price_preview_links_to_the_comparison(backend):
    app = AppTest.from_file(APP, default_timeout=30).run()
    assert not app.exception
    click(app, "See the price comparison")
    assert app.query_params["view"] == "demo"
    assert app.query_params["step"] == "prices"
    assert not app.exception


def test_public_sample_has_only_fictional_prices(backend):
    response = backend[0].get("/demo/plan")
    assert response.status_code == 200
    sample = response.json()
    assert len(sample["days"]) == 7
    assert sample["shopping"]["is_test_data"]
    assert len(sample["shopping"]["chains"]) == 3
    assert sample["shopping"]["saving_percent"] >= 0


def test_sample_swipes_change_the_plan_without_saving_a_profile(backend):
    _, db = backend
    app = AppTest.from_file(APP, default_timeout=30)
    app.query_params["view"] = "taste-demo"
    app.run()
    initial = app.session_state["demo_taste_round"]["deck"]["recipes"][0]["id"]
    click(app, "Not for me")
    click(app, "See the weekly plan")
    assert not app.exception and not db
    plan = app.session_state["sample_plan"]
    assert all(entry["recipe"]["id"] != initial
               for day in plan["days"] for entry in day["meals"] if entry["recipe"])
    assert plan["shopping"]["is_test_data"]


def test_sample_skip_moves_to_next_recipe_without_a_vote(backend):
    app = AppTest.from_file(APP, default_timeout=30)
    app.query_params["view"] = "taste-demo"
    app.query_params["lang"] = "he"
    app.run()
    click(app, "דילוג על המתכון")
    round_state = app.session_state["demo_taste_round"]
    assert not app.exception
    assert round_state["index"] == 1
    assert round_state["votes"] == {}
    click(app, "לא בשבילי")
    round_state = app.session_state["demo_taste_round"]
    assert round_state["index"] == 2
    assert round_state["votes"] == {round_state["deck"]["recipes"][1]["id"]: "dislike"}


def test_account_creation_reports_missing_configuration(backend, monkeypatch):
    def unavailable(_):
        raise RuntimeError("Missing configuration")

    monkeypatch.setattr(auth, "require", unavailable)
    app = create_account(start())
    assert app.error[0].value == "Error: Account sign-in is not configured on this instance."
    assert any(button.label == "Try recipe discovery without an account" for button in app.button)
    assert not backend[1]
