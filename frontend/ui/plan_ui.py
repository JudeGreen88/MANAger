"""Weekly plan view for the data calculated by the backend."""
from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Callable
from urllib.parse import urlencode

import streamlit as st

import api_client as api
from ui.i18n import api_error, localized, option, price, tr, unit_label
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


def weekly_plan_screen(plan: dict, token: str, open_shopping: Callable[[], None]) -> None:
    targets = plan["targets"]
    to_shopping = tr("Open the shopping list and prices", "לרשימת הקניות ולמחירים")
    st.header(tr("Your week", "התפריט השבועי שלך"))
    where_to_buy(plan["shopping"])
    st.button(to_shopping, type="primary", on_click=open_shopping, key="to-shopping-top")
    _next_week(plan, token)
    _test_data_notice()
    st.caption(tr("Quantities are for one person. Weigh rice and pasta dry. Read product labels for allergens and kashrut.",
                  "הכמויות מיועדות לאדם אחד. יש לשקול אורז ופסטה לפני הבישול ולבדוק אלרגנים וכשרות על האריזה."))
    if plan["chosen_by_claude"]:
        st.caption(tr("Claude (AI) suggested meals from the recipes that fit your answers. The app checked them and "
                      "calculated the quantities, nutrition and prices.",
                      "Claude (בינה מלאכותית) הציע ארוחות מתוך המתכונים שמתאימים לתשובות שלך. האפליקציה בדקה אותן "
                      "וחישבה את הכמויות, הערכים התזונתיים והמחירים."))
    if plan.get("repeats_for_budget"):
        st.caption(tr("Some recipes come back this week to lower the price of your basket.",
                      "חלק מהמתכונים חוזרים השבוע כדי להוזיל את הסל שלך."))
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
                photo, details = st.columns([1, 1.6])
                _meal(meals[0], photo, details)
                _swap(day["day"], meals[0], token, details)
            else:
                for entry, column in zip(meals, st.columns(len(meals))):
                    _meal(entry, column, column)
                    _swap(day["day"], entry, token, column)
    st.button(to_shopping, type="primary", on_click=open_shopping, key="to-shopping-bottom")


def _next_week(plan: dict, token: str) -> None:
    """The button for a new week. It asks first, because the current week is not kept."""
    state = st.session_state
    if state.pop("next_week_done", False):
        st.success(tr("Your next week is ready. The shopping list and prices are updated.",
                      "התפריט לשבוע הבא מוכן. רשימת הקניות והמחירים עודכנו."))
    meals = [meal for day in plan["days"] for meal in day["meals"] if meal["recipe"]]
    again = sum(meal.get("in_last_week", False) and not meal["swapped"] for meal in meals)
    if again:
        why = tr("They keep the basket within your budget.", "הן עוזרות לסל להישאר בתקציב שלך.") if plan[
            "brought_back_for_budget"] else tr("Not enough other recipes fit your answers.",
                                               "אין מספיק מתכונים אחרים שמתאימים לתשובות שלך.")
        st.info(tr(f"{again} of {len(meals)} meals were also in last week's plan. {why}",
                   f"{again} מתוך {len(meals)} הארוחות הופיעו גם בתפריט של השבוע שעבר. {why}"))
    asking = state.get("asking_next_week", False)
    if st.button(tr("Keep this week", "להישאר עם התפריט הזה") if asking else tr("Plan next week", "תפריט לשבוע הבא"),
                 key="next-week"):  # stays in place, so the keyboard focus does too
        state.asking_next_week = not asking
        st.rerun()
    if not asking:
        return
    with st.container(border=True, key="next-week-panel"):
        st.write(tr("This builds a new week from the same answers and avoids this week's recipes where it can. "
                    "It replaces this week, the meals you swapped and the items you checked off. "
                    "You cannot bring this week back.",
                    "ייבנה תפריט חדש לפי אותן תשובות, ובמידת האפשר בלי המתכונים של השבוע. "
                    "הוא יחליף את התפריט הנוכחי, את הארוחות שהחלפת ואת הסימונים ברשימת הקניות. "
                    "אי אפשר לשחזר את התפריט הנוכחי."))
        if not st.button(tr("Build next week", "לבנות את התפריט החדש"), type="primary", key="build-next-week"):
            return
        try:
            with st.spinner(tr("Choosing the meals. This can take up to a minute.",
                               "הארוחות נבחרות. זה יכול לקחת עד דקה.")):
                state.plan = api.call("POST", "/plan/next", token, timeout=api.PLANNING_TIMEOUT)
        except api.SessionExpired:
            raise
        except api.ApiError as error:
            st.error(api_error(str(error)))
            return
    for key in [key for key in state if str(key).startswith("buy_")]:
        state[key] = False
    for key in ("swap", "swap_done", "asking_next_week"):
        state.pop(key, None)
    state.next_week_done = True
    state.focus = "next-week"
    st.rerun()


def _test_data_notice() -> None:
    st.warning(tr("Test data: recipes and nutrition values are examples.",
                  "נתוני בדיקה: המתכונים והערכים התזונתיים הם להמחשה."))


def sample_week_screen(plan: dict) -> None:
    st.subheader(tr("Seven dinners for one", "שבע ארוחות ערב לאדם אחד"))
    _test_data_notice()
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


def _swap(day: str, entry: dict, token: str, column) -> None:
    """The swap button of one meal and, while it is open, the suggestions below it."""
    if entry["recipe"] is None:
        return
    meal, state, key = entry["meal"], st.session_state, f"{day}_{entry['meal']}"
    named = tr(f"{day} {option(meal).lower()}", f"{option(meal)}, {DAYS_HE[day]}")
    with column:
        if state.get("swap_done", {}).get("key") == key:
            st.success(state.swap_done["text"])
        current = state.get("swap")
        is_open = current is not None and current["key"] == key
        label = tr(f"Close the suggestions for {named}", f"סגירת ההצעות: {named}") if is_open else tr(
            f"Swap {named}", f"החלפת {named}")
        if st.button(label, key=f"swap_{key}"):  # stays in place, so the keyboard focus does too
            state.pop("swap_done", None)
            if is_open:
                state.pop("swap", None)
                st.rerun()
            _load_options(token, key, day, meal, 0)
        if not is_open:
            return
        with st.container(border=True, key="swap-panel"):
            st.markdown(f"**{tr(f'Choose another meal for {named}', f'בחירת מנה אחרת: {named}')}**")
            if not current["options"]:
                st.write(tr("No other recipe fits your answers.", "אין מתכון נוסף שמתאים לתשובות שלך."))
            for recipe in current["options"]:
                _photo(recipe)
                st.markdown(f"**{localized(recipe)}**")
                st.caption(_option_facts(recipe))
                if st.button(tr(f"Choose {recipe['name']}", f"לבחור: {localized(recipe)}"),
                             key=f"choose_{key}_{recipe['id']}", type="primary"):
                    _save_swap(token, key, day, meal, recipe["id"])
            if current["more"] or current["skip"]:
                if st.button(tr("Show other suggestions", "הצעות אחרות"), key=f"more_{key}"):
                    after = current["skip"] + len(current["options"]) if current["more"] else 0
                    _load_options(token, key, day, meal, after)
            if entry["swapped"] and st.button(
                    tr("Bring back the original meal", "להחזיר את המנה המקורית"), key=f"restore_{key}"):
                _save_swap(token, key, day, meal, None)


def _option_facts(recipe: dict) -> str:
    change = recipe["price_change"]
    if abs(change) < .01:
        cost = tr("same basket price", "מחיר הסל לא משתנה")
    elif change > 0:
        cost = tr(f"basket goes up by {price(change)}", f"הסל מתייקר ב־{price(change)}")
    else:
        cost = tr(f"basket goes down by {price(-change)}", f"הסל מוזל ב־{price(-change)}")
    facts = [_duration(recipe), tr(f"about {recipe['kcal']:.0f} kcal and {recipe['protein']:.0f} g protein",
                                  f"כ־{recipe['kcal']:.0f} קק״ל ו־{recipe['protein']:.0f} גרם חלבון"), cost]
    if recipe["partial"]:
        facts.append(tr("some prices are unknown, so the change is partial",
                        "חלק מהמחירים אינם ידועים, ולכן השינוי חלקי"))
    if recipe["over_budget"]:
        facts.append(tr("over your budget ceiling", "מעל תקרת התקציב שלך"))
    return " · ".join(facts)


def _load_options(token: str, key: str, day: str, meal: str, skip: int) -> None:
    try:
        found = api.call("GET", "/plan/swap?" + urlencode({"day": day, "meal": meal, "skip": skip}), token)
    except api.SessionExpired:
        raise
    except api.ApiError as error:
        st.error(api_error(str(error)))
        return
    st.session_state.swap = {"key": key, "skip": skip, **found}
    st.rerun()


def _save_swap(token: str, key: str, day: str, meal: str, recipe_id: str | None) -> None:
    state = st.session_state
    try:
        plan = api.call("PUT", "/plan/swap", token, {"day": day, "meal": meal, "recipe_id": recipe_id})
    except api.SessionExpired:
        raise
    except api.ApiError as error:
        st.error(api_error(str(error)))
        return
    before = {item["id"]: item["chains"] for item in state.plan["shopping"]["items"]}
    for item in plan["shopping"]["items"]:  # an amount that changed has to be checked off again
        if state.get(f"buy_{item['id']}") and before.get(item["id"]) != item["chains"]:
            state[f"buy_{item['id']}"] = False
    recipe = next(entry["recipe"] for planned in plan["days"] if planned["day"] == day
                  for entry in planned["meals"] if entry["meal"] == meal)
    state.plan = plan
    state.pop("swap", None)
    state.focus = f"swap_{key}"
    state.swap_done = {"key": key, "text": tr(
        f"Saved: {recipe['name']}. The shopping list and prices are updated.",
        f"נשמר: {localized(recipe)}. רשימת הקניות והמחירים עודכנו.")}
    st.rerun()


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
