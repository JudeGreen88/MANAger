"""Streamlit screens for the questionnaire and the saved profile."""
from __future__ import annotations

from typing import Optional

import streamlit as st

import api_client as api

LABELS = {
    "female": "Female", "male": "Male",
    "strength": "Strength", "cardio": "Cardio",
    "lose": "Lose weight", "maintain": "Keep my weight", "gain": "Gain muscle",
    "healthy": "Healthy", "relaxed": "Relaxed",
    "breakfast": "Breakfast", "lunch": "Lunch", "dinner": "Dinner",
    "gluten": "Gluten", "dairy": "Dairy (lactose)", "nuts": "Nuts and peanuts",
    "eggs": "Eggs", "soy": "Soy", "fish": "Fish", "sesame": "Sesame",
    "none": "No special diet", "vegetarian": "Vegetarian", "vegan": "Vegan",
    "keep": "I keep kashrut", "not_a_factor": "Kashrut is not a factor for me",
    0: "Strict: never over", 10: "Flexible: up to 10% over",
}
SAVE_FAILED = "Error: could not reach the database. Your answers were not saved. Try again."


def _number(name: str, saved: dict, numbers: dict, step=1):
    label, low, high = numbers[name]
    value = saved.get(name)
    cast = float if isinstance(step, float) else int
    return st.number_input(
        label, min_value=cast(low), max_value=cast(high), step=step, key=f"q_{name}",
        value=None if value is None else cast(value),
    )


def _one(label: str, name: str, options, saved: dict):
    value = saved.get(name)
    return st.radio(
        label, options, format_func=LABELS.get, horizontal=True, key=f"q_{name}",
        index=options.index(value) if value in options else None,
    )


def _many(label: str, name: str, options, saved: dict, names=LABELS):
    default = [v for v in saved.get(name, ()) if v in options]
    return tuple(st.multiselect(label, options, default=default, format_func=names.get, key=f"q_{name}"))


def questionnaire(token: str, saved: Optional[dict], options: dict) -> None:
    saved = saved or {}
    numbers = options["numbers"]
    food_names = {f["id"]: f["name"] for f in options["foods"] if not f["pantry_staple"]}
    foods = list(food_names)

    st.subheader("Tell us about you")
    st.write(
        "Your answers, including health and kashrut choices, are saved in the app's "
        "database so the plan can fit you. You can change or delete them at any time."
    )
    with st.form("questionnaire"):
        st.subheader("About you")
        answers = {
            "age": _number("age", saved, numbers),
            "height_cm": _number("height_cm", saved, numbers),
            "weight_kg": _number("weight_kg", saved, numbers, step=0.5),
            "sex": _one("Sex", "sex", options["sexes"], saved),
        }
        st.subheader("Training")
        answers.update(
            training_per_week=_number("training_per_week", saved, numbers),
            training_types=_many("Type of training", "training_types", options["training_types"], saved),
            goal=_one("Training goal", "goal", options["goals"], saved),
        )
        st.subheader("Food and habits")
        answers.update(
            liked=_many("Foods you like (test catalogue)", "liked", foods, saved, food_names),
            disliked=_many("Foods you dislike (test catalogue)", "disliked", foods, saved, food_names),
            meals=_many("Meals to plan", "meals", options["meals"], saved),
            style=_one("Eating style", "style", options["styles"], saved),
        )
        st.subheader("Sensitivities and diet")
        answers.update(
            allergens=_many("Sensitivities and allergies", "allergens",
                            options["allergens"], saved),
            diet=_one("Diet", "diet", options["diets"], saved),
            kashrut=_one("Kashrut", "kashrut", options["kashrut"], saved),
        )
        st.caption("Recipes that mix meat and dairy are shown only if kashrut is not a factor for "
                   "you. Product certification is not checked. Always read the product label.")
        st.subheader("Budget")
        answers.update(
            current_weekly_spend=_number("current_weekly_spend", saved, numbers),
            target_weekly_budget=_number("target_weekly_budget", saved, numbers),
            flexibility_percent=_one("Budget flexibility", "flexibility_percent",
                                     options["flexibility_percent"], saved),
            people=_number("people", saved, numbers),
        )
        submitted = st.form_submit_button("Save my profile")
    if not submitted:
        return
    try:
        st.session_state.saved = api.call("PUT", "/profile", token, answers)
    except api.SessionExpired:
        raise
    except api.ApiError as error:
        if error.errors:
            st.error("Error: please fix these answers.\n\n"
                     + "\n".join(f"- {e}" for e in error.errors))
        else:  # never show database details to the user
            st.error(SAVE_FAILED)
        return
    st.session_state.pop("plan", None)
    st.session_state.editing = False
    st.rerun()


def _listed(values, names=LABELS) -> str:
    return ", ".join(names.get(v, v) for v in values) or "None"


def summary(token: str, saved: dict, options: dict) -> None:
    profile, targets = saved["profile"], saved["summary"]
    food_names = {f["id"]: f["name"] for f in options["foods"]}
    st.subheader("Your profile is saved")
    st.text(
        f"Weekly budget ceiling: ₪{targets['budget_ceiling']:g}\n"
        f"Meals to plan: {_listed(profile['meals'])}\n"
        f"People: {profile['people']}\n"
        f"Sensitivities: {_listed(profile['allergens'])}\n"
        f"Diet: {LABELS[profile['diet']]}\n"
        f"Kashrut: {LABELS[profile['kashrut']]}\n"
        f"Liked: {_listed(profile['liked'], food_names)}\n"
        f"Disliked: {_listed(profile['disliked'], food_names)}"
    )
    st.subheader("Your daily targets (estimate)")
    st.text(
        f"Calories: about {targets['kcal']} kcal per day\n"
        f"Protein: about {targets['protein_g']} g per day"
    )
    if targets["deficit_skipped"]:
        st.info("Note: your weight is already low for your height, so no calories were "
                "taken off for losing weight. Consider talking to a doctor or dietitian.")
    st.caption("An estimate for the whole day, including meals you do not plan here. "
               "It is not medical advice.")
    if st.button("Change my answers"):
        st.session_state.editing = True
        st.rerun()
    if st.button("Delete my profile"):
        try:
            api.call("DELETE", "/profile", token)
        except api.SessionExpired:
            raise
        except api.ApiError:
            st.error("Error: could not delete the profile. Try again.")
            return
        st.session_state.saved = {"profile": None, "summary": None}
        st.session_state.pop("plan", None)
        st.rerun()
