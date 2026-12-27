"""Weekly plan view for the data calculated by the backend."""
from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Callable

import streamlit as st

import api_client as api
from ui.i18n import api_error, localized, option, tr, unit_label
from ui.shopping_ui import where_to_buy

PHOTOS = Path(__file__).resolve().parents[1] / "static" / "recipes"

DAYS_HE = {
    "Sunday": "יום ראשון", "Monday": "יום שני", "Tuesday": "יום שלישי",
    "Wednesday": "יום רביעי", "Thursday": "יום חמישי", "Friday": "יום שישי", "Saturday": "שבת",
}


def load_plan(token: str) -> dict | None:
    if "plan" not in st.session_state:
        try:
            st.session_state.plan = api.call("GET", "/plan", token)
        except api.SessionExpired:
            raise
        except api.ApiError as error:
            st.error(api_error(str(error)))
            return None
    return st.session_state.plan


def weekly_plan_screen(plan: dict, open_shopping: Callable[[], None]) -> None:
    targets = plan["targets"]
    to_shopping = tr("Open the shopping list and prices", "לרשימת הקניות ולמחירים")
    st.header(tr("Your week", "התפריט השבועי שלך"))
    where_to_buy(plan["shopping"])
    st.button(to_shopping, type="primary", on_click=open_shopping, key="to-shopping-top")
    st.warning(tr("Test data: recipes and nutrition values are examples.",
                  "נתוני בדיקה: המתכונים והערכים התזונתיים הם להמחשה."))
    st.caption(tr("Quantities are for one person. Weigh rice and pasta dry. Read product labels for allergens and kashrut.",
                  "הכמויות מיועדות לאדם אחד. יש לשקול אורז ופסטה לפני הבישול ולבדוק אלרגנים וכשרות על האריזה."))
    if any(meal["recipe"] is None for day in plan["days"] for meal in day["meals"]):
        st.error(tr("Some meals have no matching recipe. Review your preferences to find more options.",
                    "לחלק מהארוחות לא נמצא מתכון מתאים. אפשר לעדכן את ההעדפות כדי להרחיב את המבחר."))

    for day in plan["days"]:
        weekday = tr(day["day"], DAYS_HE.get(day["day"], day["day"]))
        with st.container(border=True):
            st.subheader(weekday)
            st.caption(tr(
                f"{day['kcal']:.0f} / {targets['kcal']} kcal · {day['protein']:.0f} / {targets['protein_g']} g protein",
                f"{day['kcal']:.0f} מתוך {targets['kcal']} קק״ל · {day['protein']:.0f} מתוך {targets['protein_g']} גרם חלבון",
            ))
            meals = day["meals"]
            if len(meals) == 1:
                _meal(meals[0], *st.columns([1, 1.6]))
            else:
                for entry, column in zip(meals, st.columns(len(meals))):
                    _meal(entry, column, column)
    st.button(to_shopping, type="primary", on_click=open_shopping, key="to-shopping-bottom")


def sample_week_screen(plan: dict) -> None:
    st.subheader(tr("Seven dinners for one", "שבע ארוחות ערב לאדם אחד"))
    st.caption(tr(
        "Open any day for the ingredients and cooking steps.",
        "פתחו יום כדי לראות את המרכיבים ואת שלבי ההכנה.",
    ))
    for day in plan["days"]:
        weekday = tr(day["day"], DAYS_HE.get(day["day"], day["day"]))
        entry = next((meal for meal in day["meals"] if meal["meal"] == "dinner"), None)
        recipe = entry["recipe"] if entry else None
        if recipe is None:
            st.write(f"{weekday} · {tr('No matching recipe', 'לא נמצא מתכון מתאים')}")
            continue
        photo, details = st.columns([1, 1.6])
        with photo:
            _photo(recipe)
        with details.expander(f"{weekday} · {localized(recipe)} · {_duration(recipe)}"):
            _recipe_details(recipe)


def _meal(entry: dict, photo_column, details_column) -> None:
    meal, recipe = option(entry["meal"]), entry["recipe"]
    if recipe is None:
        details_column.write(f"{meal} · {tr('No matching recipe', 'לא נמצא מתכון מתאים')}")
        return
    with photo_column:
        _photo(recipe)
    with details_column.expander(f"{meal} · {localized(recipe)}"):
        _recipe_details(recipe)


def _photo(recipe: dict) -> None:
    """Decorative: the recipe name is always written next to it, so the alt text is empty."""
    if (PHOTOS / f"{recipe['id']}.webp").is_file():
        st.html(f'<img class="mana-meal-photo" src="app/static/recipes/{escape(recipe["id"])}.webp" '
                'alt="" loading="lazy">')


def _duration(recipe: dict) -> str:
    return tr(f"{recipe['minutes']} min", f"{recipe['minutes']} דק׳")


def _recipe_details(recipe: dict) -> None:
    minutes = _duration(recipe)
    st.caption(tr(
        f"{minutes} · about {recipe['kcal']:.0f} kcal and {recipe['protein']:.0f} g protein",
        f"{minutes} · כ־{recipe['kcal']:.0f} קק״ל ו־{recipe['protein']:.0f} גרם חלבון",
    ))
    st.markdown("\n".join(
        f"- {localized(item)}: {item['quantity']:g} {unit_label(item['unit'])}" for item in recipe["ingredients"]
    ))
    st.markdown(localized(recipe, "steps"))
    st.caption(tr(
        f"Carbs: about {recipe['carbs']:.0f} g · Fat: about {recipe['fat']:.0f} g",
        f"פחמימות: כ־{recipe['carbs']:.0f} גרם · שומן: כ־{recipe['fat']:.0f} גרם",
    ))
