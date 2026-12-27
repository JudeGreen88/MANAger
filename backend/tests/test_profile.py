"""Profile rules, offline with test data."""
from dataclasses import replace

import pytest

from manager import profile_store
from manager.profile import Profile

COMPLETE = Profile(  # test data
    age=23, height_cm=170, weight_kg=65.5, sex="female", training_per_week=2,
    training_types=("cardio",), goal="maintain", liked=("pasta",), disliked=("tofu",),
    meals=("lunch", "dinner"), style="healthy", allergens=("dairy",), diet="vegetarian",
    kashrut="keep", current_weekly_spend=300, target_weekly_budget=250,
    flexibility_percent=10, people=1, neighbourhood="rehavia",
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



@pytest.mark.parametrize("answer,kosher_only", [("keep", True), (None, True), ("not_a_factor", False)])
def test_only_an_explicit_answer_allows_non_kosher_recipes(answer, kosher_only):
    assert replace(COMPLETE, kashrut=answer).restrictions().kosher is kosher_only


@pytest.mark.parametrize("old,answer", [(True, "keep"), (False, None)])
def test_old_kashrut_checkbox_is_read_safely(old, answer):
    stored = {k: v for k, v in COMPLETE.to_dict().items() if k != "kashrut"}
    assert Profile.from_dict({**stored, "kosher": old}).kashrut == answer


@pytest.mark.parametrize("change,label", [
    ({"age": None}, "Age"),
    ({"height_cm": 20}, "Height"),
    ({"meals": ()}, "Meals"),
    ({"sex": None}, "Sex"),
    ({"kashrut": None}, "Kashrut"),
    ({"disliked": ("pasta",)}, "Foods"),
    ({"flexibility_percent": 50}, "Budget flexibility"),
    ({"neighbourhood": "31.77,35.21"}, "Neighbourhood"),
])
def test_bad_answers_are_named(change, label):
    assert any(e.startswith(label) for e in replace(COMPLETE, **change).errors())


def test_a_profile_saved_before_the_neighbourhood_question_stays_valid():
    stored = {k: v for k, v in COMPLETE.to_dict().items() if k != "neighbourhood"}
    old = Profile.from_dict(stored)
    assert old.neighbourhood is None and old.errors() == []


def test_incomplete_profile_is_never_saved():
    with pytest.raises(ValueError):
        profile_store.save_profile("test-id", Profile())
