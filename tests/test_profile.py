"""Questionnaire and profile, offline with test data."""
from dataclasses import replace
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from manager import profile_store
from manager.auth import User
from manager.profile import Profile

APP = str(Path(__file__).resolve().parent.parent / "app.py")

COMPLETE = Profile(  # test data
    age=23, height_cm=170, weight_kg=65.5, sex="female", training_per_week=2,
    training_types=("cardio",), goal="maintain", liked=("pasta",), disliked=("tofu",),
    meals=("lunch", "dinner"), style="healthy", allergens=("dairy",), diet="vegetarian",
    kosher=True, current_weekly_spend=300, target_weekly_budget=250,
    flexibility_percent=10, people=1,
)


def test_complete_profile_is_valid_and_survives_storage():
    assert COMPLETE.errors() == []
    stored = {k: list(v) if isinstance(v, tuple) else v for k, v in COMPLETE.to_dict().items()}
    assert Profile.from_dict(stored) == COMPLETE


@pytest.mark.parametrize("percent,ceiling", [(0, 250), (10, 275)])
def test_budget_ceiling(percent, ceiling):
    assert replace(COMPLETE, flexibility_percent=percent).budget_ceiling() == ceiling


def test_restrictions_follow_the_answers():
    r = COMPLETE.restrictions()
    assert r.allergens == {"dairy"} and r.vegetarian and r.kosher and not r.vegan


@pytest.mark.parametrize("change,label", [
    ({"age": None}, "Age"),
    ({"height_cm": 20}, "Height"),
    ({"meals": ()}, "Meals"),
    ({"sex": None}, "Sex"),
    ({"disliked": ("pasta",)}, "Foods"),
    ({"flexibility_percent": 50}, "Budget flexibility"),
])
def test_bad_answers_are_named(change, label):
    assert any(e.startswith(label) for e in replace(COMPLETE, **change).errors())


def test_incomplete_profile_is_never_saved():
    with pytest.raises(ValueError):
        profile_store.save_profile("test-id", Profile())


def signed_in(monkeypatch, saved):
    db = dict(saved)
    monkeypatch.setattr(profile_store, "load_profile", db.get)
    monkeypatch.setattr(profile_store, "save_profile", db.__setitem__)
    monkeypatch.setattr(profile_store, "delete_profile", db.pop)
    app = AppTest.from_file(APP, default_timeout=30)
    app.session_state["user"] = User("test-id", "Test data", "a@example.test")
    return app.run(), db


def click(app, label):
    return next(b for b in app.button if b.label == label).click().run()


def test_empty_form_shows_errors_and_saves_nothing(monkeypatch):
    app, db = signed_in(monkeypatch, {})
    click(app, "Save my profile")
    assert "Age: enter a number" in app.error[0].value and not db


def test_fill_save_edit_and_delete(monkeypatch):
    app, db = signed_in(monkeypatch, {})
    for name in ("age", "height_cm", "weight_kg", "training_per_week",
                 "current_weekly_spend", "target_weekly_budget", "people"):
        app.number_input(key=f"q_{name}").set_value(getattr(COMPLETE, name))
    for name in ("sex", "goal", "style", "diet", "flexibility_percent"):
        app.radio(key=f"q_{name}").set_value(getattr(COMPLETE, name))
    for name in ("training_types", "liked", "disliked", "meals", "allergens"):
        app.multiselect(key=f"q_{name}").set_value(list(getattr(COMPLETE, name)))
    app.checkbox(key="q_kosher").check()
    click(app, "Save my profile")
    assert db["test-id"] == COMPLETE
    assert any("Weekly budget ceiling: ₪275" in t.value for t in app.text)
    assert any("about 1980 kcal" in t.value for t in app.text)
    assert not app.exception and [h.value for h in app.header] == ["Your week", "Shopping and prices"]
    assert "Test data" in app.warning[0].value
    assert {"Sunday", "Saturday"} <= {s.value for s in app.subheader}
    click(app, "Change my answers")
    assert app.number_input(key="q_age").value == 23
    click(app, "Save my profile")
    click(app, "Delete my profile")
    assert not db
