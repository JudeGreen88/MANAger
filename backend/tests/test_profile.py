"""Profile rules, offline with test data."""
from dataclasses import replace

import pytest

from manager import profile_store
from manager.profile import Profile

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
