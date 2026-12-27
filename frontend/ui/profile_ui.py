"""Streamlit screens for the questionnaire and the saved profile."""
from __future__ import annotations

from typing import Optional

import streamlit as st

import api_client as api
from ui.i18n import field_label, localized, option, tr, validation_error

SAVE_TIMEOUT = 90  # seconds: the database wakes, and Claude gets two attempts of 20 seconds

def _number(name: str, saved: dict, numbers: dict, step=1):
    label, low, high = numbers[name]
    value = saved.get(name)
    cast = float if isinstance(step, float) else int
    return st.number_input(
        field_label(label), min_value=cast(low), max_value=cast(high), step=step, key=f"q_{name}",
        value=None if value is None else cast(value),
    )


def _one(label: str, name: str, options, saved: dict):
    value = saved.get(name)
    return st.radio(
        label, options, format_func=option, horizontal=True, key=f"q_{name}",
        index=options.index(value) if value in options else None,
    )


def _many(label: str, name: str, options, saved: dict, label_option=option):
    default = [value for value in saved.get(name, ()) if value in options]
    return tuple(st.multiselect(label, options, default=default, format_func=label_option, key=f"q_{name}"))


def questionnaire(token: str, saved: Optional[dict], options: dict) -> None:
    saved = saved or {}
    numbers = options["numbers"]
    food_names = {food["id"]: localized(food) for food in options["foods"] if not food["pantry_staple"]}
    foods = list(food_names)

    st.header(tr("Set up your meal plan", "הגדרת התפריט"))
    st.caption(tr(
        "Your answers, including health and kashrut choices, are saved in the app’s database so the plan can fit you. "
        "You can change or delete them at any time.",
        "התשובות שלך, לרבות נתוני בריאות והעדפות כשרות, נשמרות במסד הנתונים לצורך התאמת התפריט. "
        "אפשר לשנות או למחוק אותן בכל עת.",
    ))
    st.caption(tr(
        "Claude, an AI service by Anthropic, may help choose the meals. It gets only the recipes that fit you, the "
        "meals you plan, your eating style and foods you like. It never gets your name, email, neighbourhood, body "
        "data, allergies or kashrut answer.",
        "ייתכן ש־Claude, שירות בינה מלאכותית של חברת Anthropic, יעזור לבחור את הארוחות. נשלחים אליו רק המתכונים "
        "שמתאימים לך, הארוחות לתכנון, סגנון האכילה והמאכלים האהובים עליך. לא נשלחים אליו שם, דוא״ל, שכונה, "
        "נתוני גוף, אלרגיות או תשובת הכשרות.",
    ))
    with st.form("questionnaire"):
        st.subheader(tr("About you", "פרטים אישיים"))
        answers = {
            "age": _number("age", saved, numbers),
            "height_cm": _number("height_cm", saved, numbers),
            "weight_kg": _number("weight_kg", saved, numbers, step=0.5),
            "sex": _one(tr("Sex", "מין"), "sex", options["sexes"], saved),
        }
        st.subheader(tr("Training", "אימונים"))
        answers.update(
            training_per_week=_number("training_per_week", saved, numbers),
            training_types=_many(tr("Type of training", "סוג אימון"), "training_types", options["training_types"], saved),
            goal=_one(tr("Training goal", "מטרת האימון"), "goal", options["goals"], saved),
        )
        st.subheader(tr("Food and habits", "מזון והרגלי אכילה"))
        answers.update(
            liked=_many(tr("Foods you like (test catalogue)", "מזונות שאוהבים (קטלוג לדוגמה)"), "liked", foods, saved, food_names.__getitem__),
            disliked=_many(tr("Foods you dislike (test catalogue)", "מזונות שלא אוהבים (קטלוג לדוגמה)"), "disliked", foods, saved, food_names.__getitem__),
            meals=_many(tr("Meals to plan", "ארוחות לתכנון"), "meals", options["meals"], saved),
            style=_one(tr("Eating style", "סגנון אכילה"), "style", options["styles"], saved),
        )
        st.subheader(tr("Sensitivities and diet", "רגישויות ותזונה"))
        answers.update(
            allergens=_many(tr("Sensitivities and allergies", "רגישויות ואלרגיות"), "allergens", options["allergens"], saved),
            diet=_one(tr("Diet", "סוג תזונה"), "diet", options["diets"], saved),
            kashrut=_one(tr("Kashrut", "כשרות"), "kashrut", options["kashrut"], saved),
        )
        st.caption(tr(
            "Recipes that mix meat and dairy are shown only if kashrut is not a factor for you. "
            "Product certification is not checked. Always read the product label.",
            "מתכונים שמשלבים בשר וחלב יוצגו רק אם כשרות אינה שיקול עבורך. "
            "לא נבדקת תעודת כשרות למוצרים. יש לקרוא תמיד את התווית.",
        ))
        st.subheader(tr("Budget", "תקציב"))
        answers.update(
            current_weekly_spend=_number("current_weekly_spend", saved, numbers),
            target_weekly_budget=_number("target_weekly_budget", saved, numbers),
            flexibility_percent=_one(tr("Budget flexibility", "גמישות התקציב"), "flexibility_percent",
                                     options["flexibility_percent"], saved),
            people=_number("people", saved, numbers),
        )
        st.subheader(tr("Where you live", "אזור המגורים"))
        areas = {area["id"]: localized(area) for area in options["neighbourhoods"]}
        ids = sorted(areas, key=lambda area: (not area.startswith("dorms_"), areas[area]))
        home = saved.get("neighbourhood")
        answers["neighbourhood"] = st.selectbox(
            tr("Neighbourhood or dorms", "שכונה או מעונות"), ids, format_func=areas.__getitem__,
            index=ids.index(home) if home in areas else None, key="q_neighbourhood",
            placeholder=tr("Choose, or type to search", "אפשר לבחור או להקליד לחיפוש"),
        )
        st.caption(tr(
            "Used to find the nearest branch of each chain. Only the neighbourhood is saved, never your exact location.",
            "משמש למציאת הסניף הקרוב של כל רשת. נשמרת רק השכונה, ולא המיקום המדויק שלך.",
        ))
        if any(meal.get("swapped") for day in st.session_state.get("plan", {}).get("days", []) for meal in day["meals"]):
            st.info(tr("Changing an answer builds a new week, without the meals you swapped.",
                       "שינוי של תשובה בונה תפריט חדש, בלי הארוחות שהחלפת."))
        submitted = st.form_submit_button(tr("Save my profile", "שמירת הפרופיל"), type="primary")
    if not submitted:
        return
    try:
        with st.spinner(tr("Saving your answers and choosing the meals. This can take up to a minute.",
                           "התשובות נשמרות והארוחות נבחרות. זה יכול לקחת עד דקה.")):
            st.session_state.saved = api.call("PUT", "/profile", token, answers, timeout=SAVE_TIMEOUT)
    except api.SessionExpired:
        raise
    except api.ApiError as error:
        if error.errors:
            heading = tr("Error: please fix these answers.", "יש לתקן את התשובות הבאות.")
            st.error(heading + "\n\n" + "\n".join(f"- {validation_error(message)}" for message in error.errors))
        else:
            st.error(tr("Error: could not reach the database. Your answers were not saved. Try again.",
                        "מסד הנתונים אינו זמין. התשובות לא נשמרו. אפשר לנסות שוב."))
        return
    _forget_plan()
    st.session_state.editing = False
    st.session_state.scroll_to_top = True
    st.rerun()


def _forget_plan() -> None:
    for key in ("plan", "swap", "swap_done"):
        st.session_state.pop(key, None)


def _listed(values, label_option=option) -> str:
    return ", ".join(label_option(value) for value in values) or tr("None", "אין")


def summary(token: str, saved: dict, options: dict) -> None:
    profile, targets = saved["profile"], saved["summary"]
    food_names = {food["id"]: localized(food) for food in options["foods"]}
    def food_name(value):
        return food_names.get(value, value)
    with st.container(border=True):
        st.header(tr("Your profile is saved", "הפרופיל שלך נשמר"))
        budget = targets["budget_ceiling"]
        meals = _listed(profile["meals"])
        allergens = _listed(profile["allergens"])
        diet = option(profile["diet"])
        kashrut = option(profile["kashrut"])
        liked = _listed(profile["liked"], food_name)
        disliked = _listed(profile["disliked"], food_name)
        home = next((localized(area) for area in options["neighbourhoods"] if area["id"] == profile["neighbourhood"]),
                    tr("Not chosen", "לא נבחרה"))
        st.text("\n".join([
            tr(f"Weekly budget ceiling: ₪{budget:g}", f"תקרת תקציב שבועית: ₪{budget:g}"),
            tr(f"Meals to plan: {meals}", f"ארוחות לתכנון: {meals}"),
            tr(f"People: {profile['people']}", f"מספר סועדים: {profile['people']}"),
            tr(f"Sensitivities: {allergens}", f"רגישויות: {allergens}"),
            tr(f"Diet: {diet}", f"סוג תזונה: {diet}"),
            tr(f"Kashrut: {kashrut}", f"כשרות: {kashrut}"),
            tr(f"Liked: {liked}", f"מזונות שאוהבים: {liked}"),
            tr(f"Disliked: {disliked}", f"מזונות שלא אוהבים: {disliked}"),
            tr(f"Neighbourhood: {home}", f"שכונה: {home}"),
        ]))
    with st.container(border=True):
        st.subheader(tr("Your daily targets (estimate)", "יעדים יומיים משוערים"))
        st.text(tr(
            f"Calories: about {targets['kcal']} kcal per day\nProtein: about {targets['protein_g']} g per day",
            f"קלוריות: כ־{targets['kcal']} קק״ל ביום\nחלבון: כ־{targets['protein_g']} גרם ביום",
        ))
        if targets["deficit_skipped"]:
            st.info(tr(
                "Note: your weight is already low for your height, so no calories were taken off for losing weight. "
                "Consider talking to a doctor or dietitian.",
                "משקלך כבר נמוך ביחס לגובהך, ולכן לא הופחתו קלוריות לצורך ירידה במשקל. "
                "כדאי לשקול התייעצות עם רופא או עם דיאטנית.",
            ))
        st.caption(tr(
            "An estimate for the whole day, including meals you do not plan here. It is not medical advice.",
            "הערכה לכל היום, כולל ארוחות שלא תכננת כאן. המידע אינו ייעוץ רפואי.",
        ))
    if st.button(tr("Change my answers", "שינוי התשובות"), type="primary"):
        st.session_state.editing = True
        st.rerun()
    if st.button(tr("Delete my profile", "מחיקת הפרופיל")):
        try:
            api.call("DELETE", "/profile", token)
        except api.SessionExpired:
            raise
        except api.ApiError:
            st.error(tr("Error: could not delete the profile. Try again.", "לא ניתן למחוק את הפרופיל. אפשר לנסות שוב."))
            return
        st.session_state.saved = {"profile": None, "summary": None}
        _forget_plan()
        st.rerun()
