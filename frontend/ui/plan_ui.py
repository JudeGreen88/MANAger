"""Streamlit screen for the weekly plan."""
from __future__ import annotations

import streamlit as st

import api_client as api
from ui.shopping_ui import shopping_screen


def weekly_plan_screen(token: str) -> None:
    if "plan" not in st.session_state:
        try:
            st.session_state.plan = api.call("GET", "/plan", token)
        except api.SessionExpired:
            raise
        except api.ApiError as error:
            st.error(f"Error: {error}")
            return
    plan = st.session_state.plan
    targets = plan["targets"]

    st.header("Your week")
    st.warning("Test data: these recipes and nutrition values are samples, not checked. "
               "Prices and the budget check are below the week.")
    st.caption("Amounts are for one person, sized towards your daily calories. "
               "Rice and pasta are weighed dry. "
               "Always read product labels for allergens and kashrut.")
    if any(m["recipe"] is None for day in plan["days"] for m in day["meals"]):
        st.error("Error: some meals have no recipe that fits your sensitivities, diet and "
                 "dislikes. Change your answers, or choose fewer foods to avoid.")

    for day in plan["days"]:
        st.subheader(day["day"])
        for entry in day["meals"]:
            meal, recipe = entry["meal"], entry["recipe"]
            if recipe is None:
                st.markdown(f"**{meal.title()}:** no matching recipe")
                continue
            st.markdown(
                f"**{meal.title()}:** {recipe['name']} · {recipe['minutes']} min · "
                f"about {recipe['kcal']:.0f} kcal, {recipe['protein']:.0f} g protein"
            )
            with st.expander(f"Details: {day['day']} {meal}"):
                st.markdown("\n".join(
                    f"- {i['name']}: {i['quantity']:g} {i['unit']}" for i in recipe["ingredients"]
                ))
                st.markdown(recipe["steps"])
                st.text(f"Carbs: about {recipe['carbs']:.0f} g\nFat: about {recipe['fat']:.0f} g")
        st.text(
            f"{day['day']} total: about {day['kcal']:.0f} of {targets['kcal']} kcal, "
            f"{day['protein']:.0f} of {targets['protein_g']} g protein"
        )
    shopping_screen(plan["shopping"])
