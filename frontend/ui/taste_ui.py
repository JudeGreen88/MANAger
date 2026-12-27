"""Recipe discovery in the onboarding flow and in the account-free sample."""

from base64 import b64encode
from functools import lru_cache
from html import escape
from pathlib import Path
from re import fullmatch

import streamlit as st

import api_client as api
from ui.i18n import api_error, localized, option, tr
from ui.public_ui import _hero_image, open_view

SWIPE = Path(__file__).with_name("taste_swipe.js").read_text(encoding="utf-8")
PHOTOS = Path(__file__).resolve().parents[1] / "assets" / "recipes"


@lru_cache(maxsize=32)
def _photo(recipe_id: str) -> str:
    if recipe_id == "chickpea_rice":
        return f"data:image/jpeg;base64,{_hero_image()}"
    if fullmatch(r"[a-z0-9_]+", recipe_id):
        path = PHOTOS / f"{recipe_id}.webp"
        if path.is_file():
            return "data:image/webp;base64," + b64encode(path.read_bytes()).decode("ascii")
    return ""


def begin() -> None:
    st.session_state.pop("taste_round", None)
    st.session_state.taste_active = True


def screen(token: str | None = None) -> None:
    demo = token is None
    key = "demo_taste_round" if demo else "taste_round"
    endpoint = "/demo/tastes" if demo else "/recipe-tastes"

    with st.container(key="taste-intro"):
        st.header(tr("Discover recipes", "גילוי מתכונים"))
        st.caption(tr(
            "Swipe to shape your weekly menu.",
            "החליקו כדי להתאים את התפריט השבועי לטעם שלכם.",
        ))

    with st.container(key="taste-deck"):
        if key not in st.session_state:
            try:
                deck = api.call("GET", endpoint, token)
            except api.SessionExpired:
                raise
            except api.ApiError as error:
                st.error(api_error(str(error)))
                if st.button(tr("See the weekly plan", "לתפריט השבועי"), key="taste-return"):
                    _finish(key, {}, demo)
                return
            st.session_state[key] = {"deck": deck, "index": 0, "votes": {}}
        current = st.session_state[key]
        recipes = current["deck"]["recipes"]
        index = current["index"]
        if index < len(recipes):
            _current_card(recipes, index, current, token)
        else:
            _ending(current, demo)
        finish_label = tr("See the weekly plan", "לתפריט השבועי")
        if st.button(finish_label, type="primary" if index >= len(recipes) else "tertiary",
                     key="taste-finish", width="stretch"):
            _finish(key, current["votes"], demo)


def _current_card(recipes: list[dict], index: int, current: dict, token: str | None) -> None:
    recipe = recipes[index]
    following = recipes[index + 1] if index + 1 < len(recipes) else None
    total = len(recipes)
    progress = tr(f"Recipe {index + 1} of {total}", f"מתכון {index + 1} מתוך {total}")
    feedback = current.pop("feedback", "")
    segments = "".join(
        f'<span data-progress="{"current" if step == index else "done" if step < index else "next"}"></span>'
        for step in range(total)
    )
    st.html(
        f'<div class="mana-taste-progress"><span>{escape(progress)}</span>'
        f'<span role="status" aria-atomic="true">{escape(feedback)}</span>'
        f'<div class="mana-taste-progress-track" aria-hidden="true">{segments}</div></div>'
    )
    if current.get("error"):
        st.error(current["error"])
    with st.container(key="taste-card"):
        _card(recipe, following, current.get("revision", 0))
    with st.container(key="taste-actions"):
        left, middle, right = st.columns(3)
        with left:
            dislike = st.button(tr("Not for me", "לא בשבילי"), key="taste-dislike")
        with middle:
            skip = st.button(tr("Skip this recipe", "דילוג על המתכון"), key="taste-skip")
        with right:
            like = st.button(tr("I like it", "אהבתי"), key="taste-like", type="primary")
    if like or dislike:
        vote = "like" if like else "dislike"
        if token is not None:
            try:
                api.call("PUT", f"/recipe-tastes/{recipe['id']}", token, {"vote": vote})
            except api.SessionExpired:
                raise
            except api.ApiError as error:
                current["error"] = api_error(str(error))
                current["revision"] = current.get("revision", 0) + 1
                st.rerun()
        current["votes"][recipe["id"]] = vote
        current["feedback"] = tr("Liked", "סומן כמועדף") if like else tr("Saved as not for me", "סומן כלא מתאים")
        st.session_state.pop("plan", None)
    if like or dislike or skip:
        if skip:
            current["feedback"] = tr("Skipped without rating", "דולג בלי דירוג")
        current.pop("error", None)
        current["index"] += 1
        st.rerun()


def _card(recipe: dict, following: dict | None, revision: int) -> None:
    title = escape(localized(recipe))
    hint = tr(
        "Swipe right to like or left to dismiss. The arrow keys work too.",
        "החליקו ימינה אם אהבתם או שמאלה אם המתכון לא בשבילכם. אפשר גם להשתמש במקשי החצים.",
    )
    minutes = recipe["minutes"]
    time = tr(f"{minutes} min", f"{minutes} דק׳")
    meals = " · ".join(option(meal) for meal in recipe["meals"])
    ingredients = ", ".join(localized(item) for item in recipe["ingredients"])
    photo = _photo(recipe["id"])
    picture = f'<img class="mana-taste-photo" src="{photo}" alt="" draggable="false">' if photo else ""
    next_photo = _photo(following["id"]) if following else ""
    preview = f'<img src="{next_photo}" alt="" draggable="false">' if next_photo else ""
    back_card = f'<div class="mana-taste-preview" aria-hidden="true">{preview}</div>' if following else ""
    like_stamp = escape(tr("Like", "אהבתי"))
    dislike_stamp = escape(tr("Not for me", "לא בשבילי"))
    test_data = tr("Sample recipe", "מתכון לדוגמה") if recipe["is_test_data"] else ""
    previous = {
        "like": tr("Previously liked", "סומן כמועדף בעבר"),
        "dislike": tr("Previously marked not for me", "סומן בעבר כלא מתאים"),
    }.get(recipe.get("vote"), "")
    st.html(
        '<div class="mana-taste-stack" data-taste-stack>'
        f'{back_card}'
        f'<article class="mana-taste-card" data-recipe-card="{escape(recipe["id"])}-{revision}" tabindex="0" '
        'aria-labelledby="taste-recipe-title" aria-describedby="taste-gesture-help">'
        f'{picture}<div class="mana-taste-tint" aria-hidden="true"></div>'
        f'<span class="mana-taste-stamp mana-taste-stamp-like" aria-hidden="true">♥ {like_stamp}</span>'
        f'<span class="mana-taste-stamp mana-taste-stamp-dislike" aria-hidden="true">× {dislike_stamp}</span>'
        f'<div class="mana-taste-card-copy"><p class="mana-taste-meal">{escape(meals)} · <bdi>{escape(time)}</bdi></p>'
        f'<h3 id="taste-recipe-title">{title}</h3>'
        f'<p class="mana-taste-ingredients">{escape(ingredients)}</p>'
        f'<p class="mana-taste-meta">{escape(" · ".join(filter(None, (test_data, previous))))}</p>'
        '</div></article></div>'
        f'<p class="mana-taste-hint" id="taste-gesture-help">{escape(hint)}</p>'
        f'<script>{SWIPE}</script>',
        unsafe_allow_javascript=True,
    )


def _ending(current: dict, demo: bool) -> None:
    if current["votes"]:
        st.success(tr(
            "Your sample week is ready to update." if demo else "Your recipe preferences are saved.",
            "אפשר לעדכן את השבוע לדוגמה." if demo else "העדפות המתכונים שלכם נשמרו.",
        ))
    elif current["deck"]["eligible"] == 0:
        st.info(tr("No sample recipes match your meal preferences.", "אין מתכונים לדוגמה שמתאימים להעדפות הארוחות."))
        if not demo and st.button(tr("Change my answers", "שינוי התשובות")):
            st.session_state.editing = True
            _finish("taste_round", {}, False)
    elif not current["deck"]["recipes"]:
        st.info(tr("You’ve rated all the recipes currently available to you.", "דירגתם את כל המתכונים הזמינים לכם כרגע."))
        if not demo and st.button(tr("Review previous choices", "בדיקה מחדש של הבחירות")):
            _review()
    else:
        st.info(tr("You can finish the week with your current preferences.", "אפשר להמשיך לתפריט עם ההעדפות הקיימות."))


def _review() -> None:
    try:
        deck = api.call("GET", "/recipe-tastes?review=true", st.session_state.token)
    except api.SessionExpired:
        raise
    except api.ApiError as error:
        st.error(api_error(str(error)))
        return
    st.session_state.taste_round = {"deck": deck, "index": 0, "votes": {}}
    st.rerun()


def _finish(key: str, votes: dict, demo: bool) -> None:
    if demo:
        if votes:
            try:
                st.session_state.sample_plan = api.call("POST", "/demo/plan", body={"votes": votes})
            except api.ApiError as error:
                st.error(api_error(str(error)))
                return
        open_view("demo")
    else:
        st.session_state.taste_active = False
    st.session_state.pop(key, None)
    st.rerun()
