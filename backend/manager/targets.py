"""Daily calorie and protein estimates (US7). Calculated in code, never by AI.

Calories: Mifflin-St Jeor resting energy, times an activity factor for the
number of training sessions, then adjusted for the goal. The activity factors,
goal adjustments and protein grams per kg are the team's working assumptions,
not medical advice; verify them before real users rely on them.
"""
from __future__ import annotations

from typing import NamedTuple

from manager.profile import Profile

# (highest sessions per week, factor)
ACTIVITY = ((0, 1.2), (2, 1.375), (4, 1.55), (6, 1.725), (14, 1.9))
GOAL_FACTOR = {"lose": 0.85, "maintain": 1.0, "gain": 1.10}
MIN_BMI_FOR_DEFICIT = 18.5


class Targets(NamedTuple):
    kcal: int
    protein_g: int
    deficit_skipped: bool  # "lose" was chosen but the weight is already low


def resting_kcal(profile: Profile) -> float:
    base = 10 * profile.weight_kg + 6.25 * profile.height_cm - 5 * profile.age
    return base + (5 if profile.sex == "male" else -161)


def _protein_per_kg(profile: Profile, goal: str) -> float:
    if goal == "gain":
        return 1.8
    if goal == "lose":
        return 1.6
    if not profile.training_per_week:
        return 0.8
    return 1.6 if "strength" in profile.training_types else 1.2


def daily_targets(profile: Profile) -> Targets:
    if profile.errors():
        raise ValueError("targets need a complete profile")
    bmi = profile.weight_kg / (profile.height_cm / 100) ** 2
    skipped = profile.goal == "lose" and bmi < MIN_BMI_FOR_DEFICIT
    goal = "maintain" if skipped else profile.goal
    factor = next(f for limit, f in ACTIVITY if profile.training_per_week <= limit)
    # A deficit never takes the target below resting energy (factor >= 1.2 * 0.85 > 1).
    kcal = resting_kcal(profile) * factor * GOAL_FACTOR[goal]
    return Targets(
        kcal=int(round(kcal, -1)),
        protein_g=round(profile.weight_kg * _protein_per_kg(profile, goal)),
        deficit_skipped=skipped,
    )
