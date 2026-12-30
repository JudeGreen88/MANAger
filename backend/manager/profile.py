"""The onboarding answers (US2-US4, US6) and what code derives from them.

Calorie and protein targets are in manager/targets.py.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Dict, FrozenSet, List, Optional, Tuple

from manager.catalogue import ALLERGENS
from manager.filters import Restrictions
from manager.locations import neighbourhoods

SEXES = ("female", "male")
TRAINING_TYPES = ("strength", "cardio")
GOALS = ("lose", "maintain", "gain")
STYLES = ("healthy", "relaxed")
MEALS = ("breakfast", "lunch", "dinner")
DIETS = ("none", "vegetarian", "vegan")
KASHRUT_ANSWERS = ("keep", "not_a_factor")
FLEXIBILITY_PERCENT = (0, 10)  # strict / up to 10% over

# field -> (label, lowest, highest)
NUMBERS = {
    "age": ("Age", 18, 99),
    "height_cm": ("Height (cm)", 120, 230),
    "weight_kg": ("Weight (kg)", 35, 250),
    "training_per_week": ("Training sessions per week", 0, 14),
    "current_weekly_spend": ("What you spend on food per week today (₪)", 0, 5000),
    "target_weekly_budget": ("What you want to spend per week (₪)", 30, 5000),
    "people": ("How many people you cook for", 1, 10),
}


@dataclass(frozen=True)
class Profile:
    age: Optional[int] = None
    height_cm: Optional[int] = None
    weight_kg: Optional[float] = None
    sex: Optional[str] = None
    training_per_week: Optional[int] = None
    training_types: Tuple[str, ...] = ()
    goal: Optional[str] = None
    liked: Tuple[str, ...] = ()  # catalogue ids
    disliked: Tuple[str, ...] = ()
    meals: Tuple[str, ...] = ()
    style: Optional[str] = None
    allergens: Tuple[str, ...] = ()
    diet: str = "none"
    kashrut: Optional[str] = None  # must be answered: no default
    current_weekly_spend: Optional[float] = None
    target_weekly_budget: Optional[float] = None
    flexibility_percent: int = 0
    people: Optional[int] = None
    neighbourhood: Optional[str] = None  # an id from locations.neighbourhoods(); nothing more exact is kept
    swaps: Dict[str, str] = field(default_factory=dict)  # planner.slot(day, meal) -> recipe id (US8)
    claude_week: Dict[str, str] = field(default_factory=dict)  # the same, for the meals Claude chose; empty: code chose
    last_week: Tuple[str, ...] = ()  # recipe ids of the week before this one, so the plan can avoid them
    brought_back: Tuple[str, ...] = ()  # the ones of last_week that may return, to keep the week within the budget
    repeats: Optional[int] = None  # meals that may bring a recipe back in the same week; None: saved before this rule
    mixed: int = 2  # how the meals of a week differ from each other, see planner.weekly_plan
    week: Dict[str, str] = field(default_factory=dict)  # "Monday:dinner" -> recipe id, every meal of the week as it was
    # chosen, so that new recipes or rules never change it; empty: saved before 2026-12-30
    checked: Dict[str, dict] = field(default_factory=dict)  # ingredient checked off the list (US11) -> packages per chain

    def errors(self) -> List[str]:
        """Problems as sentences that say what to fix; empty when valid."""
        found = []
        for name, (label, low, high) in NUMBERS.items():
            value = getattr(self, name)
            if value is None or not low <= value <= high:
                found.append(f"{label}: enter a number from {low} to {high}.")
        for value, allowed, label in (
            (self.sex, SEXES, "Sex"),
            (self.goal, GOALS, "Training goal"),
            (self.style, STYLES, "Eating style"),
            (self.diet, DIETS, "Diet"),
            (self.kashrut, KASHRUT_ANSWERS, "Kashrut"),
            (self.flexibility_percent, FLEXIBILITY_PERCENT, "Budget flexibility"),
        ):
            if value not in allowed:
                found.append(f"{label}: choose one of the options.")
        if not self.meals or set(self.meals) - set(MEALS):
            found.append("Meals: choose at least one meal to plan.")
        if set(self.training_types) - set(TRAINING_TYPES):
            found.append("Type of training: choose from the options.")
        if set(self.allergens) - ALLERGENS:
            found.append("Sensitivities: choose from the options.")
        if self.neighbourhood is not None and self.neighbourhood not in neighbourhoods():
            found.append("Neighbourhood: choose one of the options.")
        if set(self.liked) & set(self.disliked):
            found.append("Foods: the same food is both liked and disliked. Remove it from one list.")
        return found

    def budget_ceiling(self) -> float:
        """Target plus the chosen flexibility (rule 7), in shekels."""
        return round(self.target_weekly_budget * (100 + self.flexibility_percent) / 100, 2)

    def avoided(self) -> FrozenSet[str]:
        """Recipes of last week that are planned again only when there are not enough others."""
        return frozenset(self.last_week) - frozenset(self.brought_back)

    def restrictions(self) -> Restrictions:
        return Restrictions(
            allergens=frozenset(self.allergens),
            vegetarian=self.diet == "vegetarian",
            vegan=self.diet == "vegan",
            kosher=self.kashrut != "not_a_factor",  # only an explicit answer lifts it
        )

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Profile":
        known = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
        if data.get("kosher") is True:  # saved before the question had two answers
            known.setdefault("kashrut", "keep")
        return cls(**{k: tuple(v) if isinstance(v, list) else v for k, v in known.items()})
