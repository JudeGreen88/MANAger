"""Streamlit screens for the questionnaire and the saved profile."""
from __future__ import annotations

from typing import Optional

import streamlit as st

from manager import profile as p
from manager import profile_store
from manager.catalogue import load_catalogue
from manager.targets import daily_targets

LABELS = {
    "female": "Female", "male": "Male",
    "strength": "Strength", "cardio": "Cardio",
    "lose": "Lose weight", "maintain": "Keep my weight", "gain": "Gain muscle",
    "healthy": "Healthy", "relaxed": "Relaxed",
    "breakfast": "Breakfast", "lunch": "Lunch", "dinner": "Dinner",
    "gluten": "Gluten", "dairy": "Dairy (lactose)", "nuts": "Nuts", "eggs": "Eggs", "soy": "Soy",
    "none": "No special diet", "vegetarian": "Vegetarian", "vegan": "Vegan",
    0: "Strict: never over", 10: "Flexible: up to 10% over",
}
SAVE_FAILED = "Error: could not reach the database. Your answers were not saved. Try again."


def _number(name: str, saved: p.Profile, step=1):
    label, low, high = p.NUMBERS[name]
    value = getattr(saved, name)
    cast = float if isinstance(step, float) else int
    return st.number_input(
        label, min_value=cast(low), max_value=cast(high), step=step, key=f"q_{name}",
        value=None if value is None else cast(value),
    )


def _one(label: str, name: str, options, saved: p.Profile):
    value = getattr(saved, name)
    return st.radio(
        label, options, format_func=LABELS.get, horizontal=True, key=f"q_{name}",
        index=options.index(value) if value in options else None,
    )


def _many(label: str, name: str, options, saved: p.Profile, names=LABELS):
    default = [v for v in getattr(saved, name) if v in options]
    return tuple(st.multiselect(label, options, default=default, format_func=names.get, key=f"q_{name}"))


def questionnaire(user_id: str, saved: Optional[p.Profile]) -> None:
    saved = saved or p.Profile()
    catalogue = load_catalogue()
    foods = [i.id for i in catalogue.values() if not i.pantry_staple]
    food_names = {i: catalogue[i].name_en for i in foods}

    st.subheader("Tell us about you")
    st.write(
        "Your answers, including health and kashrut choices, are saved in the app's "
        "database so the plan can fit you. You can change or delete them at any time."
    )
    with st.form("questionnaire"):
        st.subheader("About you")
        answers = {
            "age": _number("age", saved),
            "height_cm": _number("height_cm", saved),
            "weight_kg": _number("weight_kg", saved, step=0.5),
            "sex": _one("Sex", "sex", p.SEXES, saved),
        }
        st.subheader("Training")
        answers.update(
            training_per_week=_number("training_per_week", saved),
            training_types=_many("Type of training", "training_types", p.TRAINING_TYPES, saved),
            goal=_one("Training goal", "goal", p.GOALS, saved),
        )
        st.subheader("Food and habits")
        answers.update(
            liked=_many("Foods you like (test catalogue)", "liked", foods, saved, food_names),
            disliked=_many("Foods you dislike (test catalogue)", "disliked", foods, saved, food_names),
            meals=_many("Meals to plan", "meals", p.MEALS, saved),
            style=_one("Eating style", "style", p.STYLES, saved),
        )
        st.subheader("Sensitivities and diet")
        answers.update(
            allergens=_many("Sensitivities and allergies", "allergens",
                            ("gluten", "dairy", "nuts", "eggs", "soy"), saved),
            diet=_one("Diet", "diet", p.DIETS, saved),
            kosher=st.checkbox("I keep kashrut", value=saved.kosher, key="q_kosher"),
        )
        st.caption("Product certification is not checked. Always read the product label.")
        st.subheader("Budget")
        answers.update(
            current_weekly_spend=_number("current_weekly_spend", saved),
            target_weekly_budget=_number("target_weekly_budget", saved),
            flexibility_percent=_one("Budget flexibility", "flexibility_percent",
                                     p.FLEXIBILITY_PERCENT, saved),
            people=_number("people", saved),
        )
        submitted = st.form_submit_button("Save my profile")
    if not submitted:
        return
    profile = p.Profile(**answers)
    errors = profile.errors()
    if errors:
        st.error("Error: please fix these answers.\n\n" + "\n".join(f"- {e}" for e in errors))
        return
    try:
        profile_store.save_profile(user_id, profile)
    except Exception:  # never show database details to the user
        st.error(SAVE_FAILED)
        return
    st.session_state.profile = profile
    st.session_state.editing = False
    st.rerun()


def _listed(values, names=LABELS) -> str:
    return ", ".join(names.get(v, v) for v in values) or "None"


def summary(user_id: str, profile: p.Profile) -> None:
    catalogue = load_catalogue()
    food_names = {i: c.name_en for i, c in catalogue.items()}
    st.subheader("Your profile is saved")
    st.text(

        f"Weekly budget ceiling: ₪{profile.budget_ceiling():g}\n"
        f"Meals to plan: {_listed(profile.meals)}\n"
        f"People: {profile.people}\n"
        f"Sensitivities: {_listed(profile.allergens)}\n"
        f"Diet: {LABELS[profile.diet]}\n"
        f"Kashrut: {'Yes' if profile.kosher else 'No'}\n"
        f"Liked: {_listed(profile.liked, food_names)}\n"
        f"Disliked: {_listed(profile.disliked, food_names)}"
    )
    targets = daily_targets(profile)
    st.subheader("Your daily targets (estimate)")
    st.text(
        f"Calories: about {targets.kcal} kcal per day\n"
        f"Protein: about {targets.protein_g} g per day"
    )
    if targets.deficit_skipped:
        st.info("Note: your weight is already low for your height, so no calories were "
                "taken off for losing weight. Consider talking to a doctor or dietitian.")
    st.caption("An estimate for the whole day, including meals you do not plan here. "
               "It is not medical advice.")
    if st.button("Change my answers"):
        st.session_state.editing = True
        st.rerun()
    if st.button("Delete my profile"):
        try:
            profile_store.delete_profile(user_id)
        except Exception:
            st.error("Error: could not delete the profile. Try again.")
            return
        st.session_state.profile = None
        st.rerun()
