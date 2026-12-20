"""Streamlit screen for the weekly plan."""
from __future__ import annotations

import streamlit as st

from manager.catalogue import load_catalogue
from manager.planner import DAYS, weekly_plan
from manager.portions import portion
from manager.profile import Profile
from manager.recipes import load_recipes, nutrition
from manager.shopping_ui import shopping_screen
from manager.targets import daily_targets


def weekly_plan_screen(profile: Profile) -> None:
    catalogue = load_catalogue()
    week = weekly_plan(load_recipes(catalogue), catalogue, profile)
    targets = daily_targets(profile)

    st.header("Your week")
    st.warning("Test data: these recipes and nutrition values are samples, not checked. "
               "Prices and the budget check are below the week.")
    st.caption("Amounts are for one person, sized towards your daily calories. "
               "Rice and pasta are weighed dry. "
               "Always read product labels for allergens and kashrut.")
    if any(recipe is None for day in week for recipe in day.values()):
        st.error("Error: some meals have no recipe that fits your sensitivities, diet and "
                 "dislikes. Change your answers, or choose fewer foods to avoid.")

    servings = []
    for day_name, day in zip(DAYS, week):
        st.subheader(day_name)
        kcal = protein = 0.0
        for meal, recipe in day.items():
            if recipe is None:
                st.markdown(f"**{meal.title()}:** no matching recipe")
                continue
            quantities = portion(recipe, meal, targets.kcal, catalogue)
            servings.append(quantities)
            n = nutrition(quantities, catalogue)
            kcal, protein = kcal + n.kcal, protein + n.protein
            st.markdown(
                f"**{meal.title()}:** {recipe.name} · {recipe.minutes} min · "
                f"about {n.kcal:.0f} kcal, {n.protein:.0f} g protein"
            )
            with st.expander(f"Details: {day_name} {meal}"):
                st.markdown("\n".join(
                    f"- {catalogue[i].name_en}: {q:g} {catalogue[i].package_unit}"
                    for i, q in quantities.items()
                ))
                st.markdown(recipe.steps)
                st.text(f"Carbs: about {n.carbs:.0f} g\nFat: about {n.fat:.0f} g")
        st.text(
            f"{day_name} total: about {kcal:.0f} of {targets.kcal} kcal, "
            f"{protein:.0f} of {targets.protein_g} g protein"
        )
    shopping_screen(servings, profile, catalogue)
