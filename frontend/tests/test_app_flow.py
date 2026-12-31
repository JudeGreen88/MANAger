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
from manager import auth, claude_planner, profile_store
from manager.catalogue import load_catalogue
from manager.recipes import load_recipes
from tests.test_auth import PASSWORD, FakeNeonAuth
from tests.test_profile import COMPLETE
from ui import stay_signed_in
from ui.plan_ui import PHOTOS

APP = str(Path(__file__).resolve().parent.parent / "app.py")
FORM_NUMBERS = ("age", "height_cm", "weight_kg", "training_per_week",
                "current_weekly_spend", "target_weekly_budget", "people")


@pytest.fixture
def backend(monkeypatch):
    monkeypatch.setattr(stay_signed_in, "saved_token", lambda: None)  # AppTest has no real cookies
    fake, db, client = FakeNeonAuth(), {}, TestClient(api.app)
    monkeypatch.setattr(auth, "require", lambda name: "https://example.test/db/auth")

    def new_session():  # its own cookie jar, the same test accounts
        session = FakeNeonAuth()
        session.users = fake.users
        return session

    monkeypatch.setattr(auth.requests, "Session", new_session)
    monkeypatch.setattr(profile_store, "load_profile", db.get)
    monkeypatch.setattr(profile_store, "save_profile", db.__setitem__)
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
    for name in ("sex", "goal", "style", "diet", "kashrut", "flexibility_percent"):
        app.radio(key=f"q_{name}").set_value(getattr(COMPLETE, name))
    for name in ("training_types", "liked", "disliked", "meals", "allergens"):
        app.multiselect(key=f"q_{name}").set_value(list(getattr(COMPLETE, name)))
    app.selectbox(key="q_neighbourhood").set_value(COMPLETE.neighbourhood)
    click(app, "Save my profile")
    assert replace(db["test-id"], repeats=None, mixed=COMPLETE.mixed, week={}) == COMPLETE
    assert any("Neighbourhood: Rehavia" in t.value for t in app.text)
    assert any("Weekly budget ceiling: ₪275" in t.value for t in app.text)
    assert any("about 1980 kcal" in t.value for t in app.text)
    assert not app.exception and [h.value for h in app.header] == ["Your week", "Shopping and prices", "Your profile is saved"]
    assert "Test data" in app.warning[0].value
    assert {"Sunday", "Saturday"} <= {s.value for s in app.subheader}
    click(app, "Change my answers")
    assert app.number_input(key="q_age").value == 23
    click(app, "Save my profile")
    click(app, "Delete my profile")
    assert not db


@pytest.mark.parametrize("header", ["", "Bearer nonsense", "Bearer e30="])
def test_api_refuses_requests_without_a_session(backend, header):
    client = backend[0]
    for method, path in (("GET", "/profile"), ("GET", "/plan"), ("GET", "/plan/swap?day=Sunday&meal=dinner"),
                         ("DELETE", "/profile")):
        assert client.request(method, path, headers={"Authorization": header}).status_code == 401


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


def test_every_choice_has_a_hebrew_label(backend):
    from ui.i18n import FIELD_NAMES_HE, OPTION_LABELS
    options = backend[0].get("/options").json()
    for group in ("sexes", "training_types", "goals", "styles", "meals", "diets", "kashrut",
                  "flexibility_percent", "allergens"):
        assert set(options[group]) <= set(OPTION_LABELS), group
    assert {"Kashrut", "Neighbourhood"} <= set(FIELD_NAMES_HE)
    assert all(area["name_he"] for area in options["neighbourhoods"])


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


@pytest.mark.parametrize("lang,label", [("en", "Test data:"), ("he", "נתוני בדיקה:")])
def test_public_sample_week_is_labelled_as_test_data(backend, lang, label):
    app = AppTest.from_file(APP, default_timeout=30)
    app.query_params["view"], app.query_params["lang"] = "demo", lang
    app.run()
    assert not app.exception
    assert [w.value.startswith(label) for w in app.tabs[0].warning] == [True]


@pytest.mark.parametrize("lang,unavailable", [
    ("en", "No comparable prices for this basket."),
    ("he", "אין מחירים להשוואה עבור הסל הזה."),
])
def test_unpriced_sample_keeps_the_list_without_a_winner_or_zero_total(backend, lang, unavailable):
    sample = backend[0].get("/demo/plan").json()
    basket = sample["shopping"]
    basket["unknown"] = [item["name"] for item in basket["items"]]
    basket["unknown_he"] = [item["name_he"] for item in basket["items"]]
    for item in basket["items"]:
        for offer in item["chains"].values():
            offer["price"] = None
    for chain in basket["chains"]:
        chain["total"] = 0
    basket.update(saving=0, saving_percent=None, baseline=0)
    app = AppTest.from_file(APP, default_timeout=30)
    app.query_params["view"], app.query_params["lang"] = "demo", lang
    app.session_state["sample_plan"] = sample
    app.run()
    assert not app.exception
    assert not any('<section class="mana-sample-basket"' in el.proto.body for el in app.get("html"))
    assert not any("₪0.00" in el.value for el in app.caption)
    assert any(unavailable in el.value for el in app.info)
    assert len(app.checkbox) == len(basket["items"])
    app.checkbox[0].check().run()
    assert app.checkbox[0].value


def test_public_sample_uses_the_dated_branch_prices(backend):
    response = backend[0].get("/demo/plan")
    assert response.status_code == 200
    sample = response.json()
    assert len(sample["days"]) == 7
    assert all(chain["branch"] and chain["file_date"] for chain in sample["shopping"]["chains"])
    assert len(sample["shopping"]["chains"]) == 3
    assert sample["shopping"]["saving_percent"] >= 0


def statement_link(app):
    return [e.proto for e in app.get("link_button") if "view=accessibility" in e.proto.url]


def test_every_screen_links_to_the_accessibility_statement(backend):
    for view in ("home", "demo", "signin", "signup"):
        app = AppTest.from_file(APP, default_timeout=30)
        app.query_params["view"] = view
        assert len(statement_link(app.run())) == 1, view
    app = create_account(start())
    assert len(statement_link(app)) == 1  # the questionnaire
    backend[1]["test-id"] = COMPLETE
    del app.session_state["saved"]
    app.run()
    assert app.tabs and len(statement_link(app)) == 1  # the plan, shopping list and profile
    assert not app.exception


@pytest.mark.parametrize("lang,title,checked", [
    ("en", "Accessibility statement", "Last checked: 2026-12-27"),
    ("he", "הצהרת נגישות", "הבדיקה האחרונה: 27/12/2026"),
])
def test_accessibility_statement_opens_without_the_backend(monkeypatch, lang, title, checked):
    def down(*args, **kwargs):
        raise requests.ConnectionError
    monkeypatch.setattr(requests, "request", down)
    app = AppTest.from_file(APP, default_timeout=30)
    app.query_params["view"], app.query_params["lang"] = "accessibility", lang
    app.run()
    assert not app.exception and not app.error
    assert app.title[0].value == title
    text = app.markdown[0].value
    assert checked in text and "mailto:team6aipro@gmail.com" in text
    assert "Phone" not in text and "טלפון:" not in text
    assert not statement_link(app)


@pytest.mark.parametrize("lang,button,shopping_tab", [
    ("en", "Open the shopping list and prices", "Shopping"),
    ("he", "לרשימת הקניות ולמחירים", "קניות"),
])
def test_weekly_plan_shows_where_to_buy_and_opens_the_shopping_tab(backend, lang, button, shopping_tab):
    backend[1]["test-id"] = COMPLETE
    app = AppTest.from_file(APP, default_timeout=30)
    app.query_params["view"], app.query_params["lang"] = "signin", lang
    create_account(app.run())
    ranking = [e.proto.body for e in app.tabs[0].get("html") if "mana-rank-list" in e.proto.body]
    assert len(ranking) == 1 and ranking[0].count("mana-rank-branch") == 3
    assert [b.label for b in app.tabs[0].button].count(button) == 2
    click(app, button)
    assert not app.exception
    assert app.session_state[f"main_tabs_{lang}"] == shopping_tab


def test_the_neighbourhood_decides_the_branches_and_distances(backend):
    client, db = backend
    token = client.post("/auth/sign-up", json={"name": "Test data", "email": "b@example.test",
                                               "password": PASSWORD}).json()["token"]
    auth_header = {"Authorization": f"Bearer {token}"}

    def branches(home):
        db["test-id"] = replace(COMPLETE, neighbourhood=home)
        chains = client.get("/plan", headers=auth_header).json()["shopping"]["chains"]
        return {c["id"]: (c["branch"], c["distance_km"]) for c in chains}

    gilo, nowhere = branches("gilo"), branches(None)
    assert gilo["shufersal"][0].startswith("Shufersal Deal Gilo") and gilo["shufersal"][1] < 1
    assert all("Talpiot" in name and km is None for name, km in nowhere.values())


def test_a_new_profile_needs_a_neighbourhood(backend):
    client, db = backend
    token = client.post("/auth/sign-up", json={"name": "Test data", "email": "b@example.test",
                                               "password": PASSWORD}).json()["token"]
    answers = replace(COMPLETE, neighbourhood=None).to_dict()
    response = client.put("/profile", json=answers, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 422 and not db
    assert response.json()["detail"]["errors"] == ["Neighbourhood: choose one of the options."]


def test_an_older_profile_is_told_how_to_choose_a_neighbourhood(backend):
    backend[1]["test-id"] = replace(COMPLETE, neighbourhood=None)
    app = create_account(start())
    assert not app.exception
    assert any("You have not chosen a neighbourhood yet" in note.value for note in app.tabs[0].info)


def saved_account(backend, **changes):
    """(request, db) for an account that already has a profile."""
    client, db = backend
    token = client.post("/auth/sign-up", json={"name": "Test data", "email": "b@example.test",
                                               "password": PASSWORD}).json()["token"]
    db["test-id"] = replace(COMPLETE, **changes)
    return (lambda method, path, body=None:
            client.request(method, path, json=body, headers={"Authorization": f"Bearer {token}"})), db


def test_swap_suggestions_tell_the_real_price_change(backend):
    call, db = saved_account(backend)
    lowest = lambda plan: plan["shopping"]["chains"][0]["total"]
    before = lowest(call("GET", "/plan").json())
    first = call("GET", "/plan/swap?day=Monday&meal=dinner").json()
    second = call("GET", "/plan/swap?day=Monday&meal=dinner&skip=3").json()
    assert len(first["options"]) == 3 and first["more"]
    assert not {r["id"] for r in first["options"]} & {r["id"] for r in second["options"]}
    for recipe in first["options"]:
        plan = call("PUT", "/plan/swap", {"day": "Monday", "meal": "dinner", "recipe_id": recipe["id"]}).json()
        assert lowest(plan) - before == pytest.approx(recipe["price_change"], abs=.005)
        assert plan["shopping"]["over_budget"] == recipe["over_budget"]


def test_a_swap_is_kept_until_an_answer_changes_or_it_is_undone(backend):
    call, db = saved_account(backend)
    original = call("GET", "/plan").json()
    choice = call("GET", "/plan/swap?day=Monday&meal=dinner").json()["options"][0]["id"]
    swap = {"day": "Monday", "meal": "dinner", "recipe_id": choice}
    call("PUT", "/plan/swap", swap)
    assert call("GET", "/plan").json() != original
    answers = replace(COMPLETE).to_dict()
    call("PUT", "/profile", answers)
    assert db["test-id"].swaps == {"Monday:dinner": choice}
    call("PUT", "/plan/swap", {**swap, "recipe_id": None})
    assert call("GET", "/plan").json() == original
    call("PUT", "/plan/swap", swap)
    call("PUT", "/profile", {**answers, "target_weekly_budget": 300})
    assert db["test-id"].swaps == {}


@pytest.mark.parametrize("body", [
    {"day": "Monday", "meal": "dinner", "recipe_id": "unicorn"},
    {"day": "Someday", "meal": "dinner", "recipe_id": None},
    {"day": "Monday", "meal": "brunch", "recipe_id": None},
])
def test_a_swap_outside_the_plan_is_refused(backend, body):
    call, db = saved_account(backend)
    assert call("PUT", "/plan/swap", body).status_code == 422
    assert db["test-id"] == COMPLETE


@pytest.mark.parametrize("lang,swap,other,restore,saved", [
    ("en", "Swap Monday dinner", "Show other suggestions", "Bring back the original meal", "Saved: "),
    ("he", "החלפת ארוחת ערב, יום שני", "הצעות אחרות", "להחזיר את המנה המקורית", "נשמר: "),
])
def test_swap_a_meal_on_the_screen_and_bring_it_back(backend, lang, swap, other, restore, saved):
    db = backend[1]
    db["test-id"] = COMPLETE
    app = AppTest.from_file(APP, default_timeout=30)
    app.query_params["view"], app.query_params["lang"] = "signin", lang
    create_account(app.run())
    labels = [b.label for b in app.button]
    assert len(labels) == len(set(labels)) + 1  # only the shopping button appears twice

    def choices():
        return [b.key for b in app.button if b.key and b.key.startswith("choose_Monday_dinner_")]

    click(app, swap)
    app.button(key="swap_Monday_dinner").click().run()  # the same button closes the suggestions
    assert not choices()
    click(app, swap)
    first = choices()
    click(app, other)
    assert len(first) == 3 and not set(first) & set(choices())
    chosen = choices()[0]
    app.button(key=chosen).click().run()
    assert not app.exception
    assert any("st-key-swap_Monday_dinner button" in e.proto.body for e in app.get("html"))  # keyboard focus
    assert db["test-id"].swaps == {"Monday:dinner": chosen.removeprefix("choose_Monday_dinner_")}
    assert any(note.value.startswith(saved) for note in app.success)
    click(app, swap)
    click(app, restore)
    assert db["test-id"].swaps == {} and not choices()


def test_a_swap_unchecks_only_the_items_whose_amount_changed(backend):
    backend[1]["test-id"] = COMPLETE
    app = create_account(start())
    for box in app.checkbox:
        box.check()
    app.run()
    before = {i["id"]: i["chains"] for i in app.session_state["plan"]["shopping"]["items"]}
    click(app, "Swap Monday dinner")
    next(b for b in app.button if b.key and b.key.startswith("choose_")).click().run()
    after = {i["id"]: i["chains"] for i in app.session_state["plan"]["shopping"]["items"]}
    assert before != after
    for item_id, chains in after.items():
        assert app.checkbox(key=f"buy_{item_id}").value == (before.get(item_id) == chains), item_id


def test_every_recipe_has_a_photo():
    recipes = {recipe.id for recipe in load_recipes(load_catalogue())}
    assert recipes <= {photo.stem for photo in PHOTOS.glob("*.webp")}


def test_weekly_plan_shows_the_photo_of_each_meal(backend):
    backend[1]["test-id"] = COMPLETE
    app = create_account(start())
    planned = [entry["recipe"]["id"] for day in app.session_state["plan"]["days"]
               for entry in day["meals"] if entry["recipe"]]
    shown = [e.proto.body for e in app.tabs[0].get("html") if "mana-meal-photo" in e.proto.body]
    assert len(shown) == len(planned)
    assert all(f"/{recipe}.webp" in photo and 'alt=""' in photo for recipe, photo in zip(planned, shown))


def answer_with(monkeypatch, choices):
    """Claude's reply, without the network. Returns the list of profiles it was asked about."""
    asked = []

    def ask(recipes, catalogue, profile, costs):
        asked.append(profile)
        return claude_planner.Answer(choices)

    monkeypatch.setattr(claude_planner, "ask", ask)
    return asked


def test_claude_is_asked_when_answers_change_and_its_week_then_stays(backend, monkeypatch):
    call, db = saved_account(backend)
    own = call("GET", "/plan").json()
    assert not own["chosen_by_claude"]
    choice = call("GET", "/plan/swap?day=Monday&meal=dinner").json()["options"][0]["id"]
    asked = answer_with(monkeypatch, {"Monday:dinner": choice, "Tuesday:dinner": "unicorn"})
    dinner = lambda plan: plan["days"][1]["meals"][-1]
    answers = COMPLETE.to_dict()

    call("PUT", "/profile", answers)  # the same answers, but the code chose the last week
    assert db["test-id"].claude_week == {"Monday:dinner": choice}
    plan = call("GET", "/plan").json()
    assert plan["chosen_by_claude"] and dinner(plan)["recipe"]["id"] == choice and not dinner(plan)["swapped"]

    call("PUT", "/profile", answers)
    assert len(asked) == 1 and call("GET", "/plan").json() == plan

    swap = call("GET", "/plan/swap?day=Monday&meal=dinner").json()["options"][0]["id"]
    assert swap != choice
    call("PUT", "/plan/swap", {"day": "Monday", "meal": "dinner", "recipe_id": swap})
    call("PUT", "/plan/swap", {"day": "Monday", "meal": "dinner", "recipe_id": None})
    assert call("GET", "/plan").json() == plan

    answer_with(monkeypatch, {})  # Claude fails after an answer changed: the code chooses
    call("PUT", "/profile", {**answers, "target_weekly_budget": 300})
    assert db["test-id"].claude_week == {} and not call("GET", "/plan").json()["chosen_by_claude"]


def test_swapped_meals_are_not_replaced_by_saving_the_same_answers(backend, monkeypatch):
    call, db = saved_account(backend, swaps={"Monday:dinner": "any"})
    asked = answer_with(monkeypatch, {})
    call("PUT", "/profile", COMPLETE.to_dict())
    assert not asked and db["test-id"].swaps


def test_claudes_week_cannot_be_sent_with_the_answers(backend):
    call, db = saved_account(backend)
    call("PUT", "/profile", {**COMPLETE.to_dict(), "claude_week": {"Monday:dinner": "unicorn"}})
    assert db["test-id"].claude_week == {}


@pytest.mark.parametrize("by_claude", [True, False])
@pytest.mark.parametrize("lang,text", [("en", "Claude (AI) suggested meals"), ("he", "Claude (בינה מלאכותית)")])
def test_the_plan_says_when_claude_chose_it(backend, lang, text, by_claude):
    choice = next(r.id for r in load_recipes(load_catalogue()) if "dinner" in r.meals)
    backend[1]["test-id"] = replace(COMPLETE, claude_week={"Monday:dinner": choice} if by_claude else {})
    app = AppTest.from_file(APP, default_timeout=30)
    app.query_params["view"], app.query_params["lang"] = "signin", lang
    app = create_account(app.run())
    assert not app.exception and app.caption
    assert any(text in c.value for c in app.caption) == by_claude


def recipes_of(plan):
    return {entry["recipe"]["id"] for day in plan["days"] for entry in day["meals"] if entry["recipe"]}


def test_next_week_is_new_saved_and_kept_when_an_answer_changes(backend, monkeypatch):
    call, db = saved_account(backend, allergens=(), kashrut="not_a_factor", diet="none", disliked=())
    answers = db["test-id"].to_dict()
    choice = call("GET", "/plan/swap?day=Monday&meal=dinner").json()["options"][0]["id"]
    first = call("PUT", "/plan/swap", {"day": "Monday", "meal": "dinner", "recipe_id": choice}).json()
    asked = answer_with(monkeypatch, {})
    second = call("POST", "/plan/next").json()
    assert len(asked) == 1 and choice in recipes_of(first)
    assert not recipes_of(first) & recipes_of(second)
    assert call("GET", "/plan").json() == second
    assert db["test-id"].swaps == {} and set(db["test-id"].last_week) == recipes_of(first)

    third = call("POST", "/plan/next").json()  # only one week back is remembered
    assert not recipes_of(second) & recipes_of(third)
    assert set(db["test-id"].last_week) == recipes_of(second)

    call("PUT", "/profile", {**answers, "target_weekly_budget": 300, "last_week": ["unicorn"]})
    assert set(db["test-id"].last_week) == recipes_of(second)


def test_next_week_stays_within_the_budget_when_a_week_that_fits_exists(backend):
    call, db = saved_account(backend, meals=("breakfast", "lunch", "dinner"), diet="none",
                             allergens=(), disliked=(), liked=(), people=1)
    first = call("GET", "/plan").json()
    lowest = lambda plan: plan["shopping"]["chains"][0]["total"]
    again = lambda plan: sum(e["in_last_week"] for d in plan["days"] for e in d["meals"])
    db["test-id"] = replace(db["test-id"], target_weekly_budget=5000)
    varied = call("POST", "/plan/next").json()
    assert lowest(varied) > lowest(first), "this test needs answers whose second week costs more"
    assert not varied["brought_back_for_budget"]

    ceiling = round((lowest(varied) + lowest(first)) / 2)
    db["test-id"] = replace(db["test-id"], target_weekly_budget=ceiling, flexibility_percent=0, last_week=())
    fitting = call("POST", "/plan/next").json()
    assert lowest(fitting) <= ceiling and not fitting["shopping"]["over_budget"]
    assert again(fitting) < 21
    assert call("GET", "/plan").json() == fitting

    db["test-id"] = replace(db["test-id"], target_weekly_budget=30, last_week=())  # nothing fits
    impossible = call("POST", "/plan/next").json()
    assert impossible["shopping"]["over_budget"] and again(impossible) <= 21 // 3
    assert len({e["recipe"]["id"] for d in impossible["days"] for e in d["meals"]}) == 21


def test_next_week_needs_a_session_and_a_profile(backend):
    call, db = saved_account(backend)
    assert backend[0].post("/plan/next").status_code == 401
    db.clear()
    assert call("POST", "/plan/next").status_code == 409


@pytest.mark.parametrize("lang,plan_next,keep,build,ready", [
    ("en", "Plan next week", "Keep this week", "Build next week", "Your next week is ready"),
    ("he", "תפריט לשבוע הבא", "להישאר עם התפריט הזה", "לבנות את התפריט החדש", "התפריט לשבוע הבא מוכן"),
])
def test_next_week_on_the_screen_asks_first(backend, lang, plan_next, keep, build, ready):
    db = backend[1]
    db["test-id"] = COMPLETE
    app = AppTest.from_file(APP, default_timeout=30)
    app.query_params["view"], app.query_params["lang"] = "signin", lang
    create_account(app.run())
    before = app.session_state["plan"]
    for box in app.checkbox:
        box.check()
    app.run()
    click(app, plan_next)
    click(app, keep)
    assert app.session_state["plan"] == before and all(box.value for box in app.checkbox)
    assert not db["test-id"].last_week and build not in [b.label for b in app.button]
    click(app, plan_next)
    click(app, build)
    assert not app.exception and any(note.value.startswith(ready) for note in app.success)
    assert recipes_of(app.session_state["plan"]) != recipes_of(before)
    assert app.checkbox and not any(box.value for box in app.checkbox)
    assert any("st-key-next-week button" in e.proto.body for e in app.get("html"))  # keyboard focus
    assert build not in [b.label for b in app.button]


def test_the_plan_says_how_many_meals_come_back(backend):
    everything = tuple(r.id for r in load_recipes(load_catalogue()))
    backend[1]["test-id"] = replace(COMPLETE, last_week=everything)
    app = create_account(start())
    assert any("were also in last week" in note.value for note in app.info)


@pytest.mark.parametrize("lang,text", [("en", "This basket is"), ("he", "הסל הזה זול")])
def test_weekly_plan_compares_the_basket_with_what_the_user_spends_today(backend, lang, text):
    backend[1]["test-id"] = COMPLETE  # spends 300; lunch and dinner only
    app = AppTest.from_file(APP, default_timeout=30)
    app.query_params["view"], app.query_params["lang"] = "signin", lang
    create_account(app.run())
    shopping = app.session_state["plan"]["shopping"]
    assert shopping["below_current_spend"] == round(300 - shopping["chains"][0]["total"], 2)
    assert shopping["not_covered"] == ["breakfast"]
    assert any(text in line.value for line in app.markdown)


def test_no_personal_saving_when_the_user_spends_nothing_today(backend):
    backend[1]["test-id"] = replace(COMPLETE, current_weekly_spend=0)
    app = create_account(start())
    assert not app.exception and not any("spend on food" in line.value for line in app.markdown)
