"""Calorie and protein estimates, checked against hand calculations (test data)."""
from dataclasses import replace

import pytest

from manager.profile import Profile
from manager.targets import daily_targets, resting_kcal
from tests.test_profile import COMPLETE


def test_resting_energy_matches_the_formula():
    assert resting_kcal(COMPLETE) == 1441.5  # 655 + 1062.5 - 115 - 161
    male = replace(COMPLETE, sex="male", age=26, height_cm=180, weight_kg=80)
    assert resting_kcal(male) == 1800


def test_targets_by_hand():
    assert daily_targets(COMPLETE)[:2] == (1980, 79)  # 1441.5 * 1.375; 65.5 * 1.2
    male = replace(COMPLETE, sex="male", age=26, height_cm=180, weight_kg=80,
                   training_per_week=4, training_types=("strength",), goal="gain")
    assert daily_targets(male)[:2] == (3070, 144)  # 1800 * 1.55 * 1.1; 80 * 1.8


@pytest.mark.parametrize("sessions,factor", [(0, 1.2), (1, 1.375), (3, 1.55), (5, 1.725), (7, 1.9)])
def test_activity_factor(sessions, factor):
    got = daily_targets(replace(COMPLETE, training_per_week=sessions)).kcal
    assert got == int(round(1441.5 * factor, -1))


def test_losing_never_goes_below_resting_energy():
    p = replace(COMPLETE, goal="lose", training_per_week=0)
    assert resting_kcal(p) < daily_targets(p).kcal < daily_targets(replace(p, goal="maintain")).kcal


def test_no_deficit_for_a_low_weight():
    low = replace(COMPLETE, weight_kg=48, goal="lose")  # BMI 16.6
    result = daily_targets(low)
    assert result.deficit_skipped
    assert result.kcal == daily_targets(replace(low, goal="maintain")).kcal


def test_incomplete_profile_is_refused():
    with pytest.raises(ValueError):
        daily_targets(Profile())
