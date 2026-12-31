"""Public landing page and interactive example from the application backend."""

from base64 import b64encode
from html import escape
from pathlib import Path

import streamlit as st

import api_client as api
from ui import plan_ui, shopping_ui
from ui.i18n import api_error, price, tr

HERO_IMAGE = Path(__file__).resolve().parents[1] / "assets" / "weeknight-bowl.jpg"


@st.cache_data(show_spinner=False)
def _hero_image() -> str:
    return b64encode(HERO_IMAGE.read_bytes()).decode("ascii")


def open_view(name: str, step: str = "") -> None:
    st.query_params["view"] = name
    if step:
        st.query_params["step"] = step
    elif "step" in st.query_params:
        del st.query_params["step"]


def _sample_plan() -> dict:
    if "sample_plan" not in st.session_state:
        st.session_state.sample_plan = api.call("GET", "/demo/plan", timeout=2)
    return st.session_state.sample_plan


def home() -> None:
    with st.container(key="public-hero"):
        content, image = st.columns([1, 1.05], gap="medium", vertical_alignment="center")
        with content:
            st.html(
                '<div class="mana-public-copy">'
                f'<p class="mana-location">{escape(tr("For students in Jerusalem", "לסטודנטים בירושלים"))}</p>'
                f'<h1>{escape(tr("Plan your meals. Spend less on groceries.", "מתכננים ארוחות. חוסכים בקניות."))}</h1>'
                f'<p>{escape(tr("Choose what to cook this week and compare the same shopping list across three supermarkets in Jerusalem.", "בוחרים מה לבשל השבוע ומשווים את אותה רשימת קניות בשלוש רשתות בירושלים."))}</p>'
                '</div>'
            )
            with st.container(key="public-actions", horizontal=True):
                st.button(
                    tr("Explore a sample week", "לשבוע לדוגמה"),
                    type="primary", on_click=open_view, args=("demo",),
                )
                st.button(tr("Sign in", "התחברות"), on_click=open_view, args=("signin",))
            st.caption(tr("Explore without creating an account.", "אפשר להתנסות בלי לפתוח חשבון."))
        with image:
            st.html(
                '<div class="mana-food-image">'
                f'<img src="data:image/jpeg;base64,{_hero_image()}" alt="" width="1200" height="800">'
                '</div>'
            )
            try:
                shopping = _sample_plan()["shopping"]
            except api.ApiError:
                pass  # The public home and sign-in remain usable if the sample is down.
            else:
                _home_basket(shopping)

    with st.container(key="public-steps"):
        for column, (title, description) in zip(st.columns(3), [
            (tr("Plan the week", "מתכננים את השבוע"),
             tr("Choose the meals you want to cook and set your budget.", "בוחרים אילו ארוחות לבשל ומגדירים תקציב.")),
            (tr("Compare the basket", "משווים את הסל"),
             tr("See what the same shopping list costs at three chains.", "רואים כמה עולה אותה רשימת קניות בשלוש רשתות.")),
            (tr("Shop with one list", "קונים עם רשימה אחת"),
             tr("Tick off items as you go through the store.", "מסמנים את המוצרים תוך כדי הקניות בחנות.")),
        ]):
            with column:
                st.subheader(title)
                st.write(description)


def demo() -> None:
    with st.container(key="sample-heading"):
        st.title(tr("A sample week", "שבוע לדוגמה"))
        st.caption(tr("A sample menu for one person, with real shelf prices from three branches in Talpiot.",
                      "תפריט לדוגמה לאדם אחד, עם מחירי מדף אמיתיים משלושה סניפים בתלפיות."))
        with st.container(horizontal=True):
            st.button(tr("Create my meal plan", "יצירת התפריט שלי"),
                      type="primary", on_click=open_view, args=("signup",))
            st.button(tr("Back to home", "חזרה לעמוד הבית"), on_click=open_view, args=("home",))

    try:
        plan = _sample_plan()
    except api.ApiError as error:
        st.error(api_error(str(error)))
        st.button(tr("Try again", "ניסיון נוסף"))
        return
    shopping = plan["shopping"]
    if shopping_ui.has_prices(shopping):
        _basket_preview(shopping, shopping["chains"][0])
    elif shopping["items"]:
        st.info(tr("No comparable prices for this basket. You can still use the shopping list.",
                   "אין מחירים להשוואה עבור הסל הזה. עדיין אפשר להשתמש ברשימת הקניות."))

    tabs = {
        "week": tr("Weekly plan", "תפריט שבועי"),
        "prices": tr("Compare prices", "השוואת מחירים"),
        "list": tr("Shopping list", "רשימת קניות"),
    }
    default = tabs.get(st.query_params.get("step", "week"), tabs["week"])
    week, prices, items = st.tabs(list(tabs.values()), default=default)
    with week:
        plan_ui.sample_week_screen(plan)
    with prices:
        shopping_ui.compare_screen(shopping, demo=True)
    with items:
        shopping_ui.checklist_screen(shopping, key_prefix="demo_")


def _home_basket(shopping: dict) -> None:
    priced_count = len(shopping["items"]) - len(shopping["unknown"])
    if not priced_count:
        return
    cheapest = shopping["chains"][0]
    name = shopping_ui.chain_name(cheapest)
    total = price(cheapest["total"])
    caption = tr(
        f"Based on {priced_count} items priced at all three chains.",
        f"מבוסס על {priced_count} מוצרים שיש להם מחיר בכל שלוש הרשתות.",
    )
    with st.container(key="home-proof"):
        st.html(
            '<section class="mana-home-proof">'
            '<div>'
            f'<h2>{escape(tr("Sample grocery basket", "סל קניות לדוגמה"))}</h2>'
            f'<p class="mana-proof-store">{escape(name)} · {escape(tr("Lowest known total", "הסכום הידוע הנמוך ביותר"))}</p>'
            f'<p class="mana-proof-scope">{escape(caption)}</p>'
            '</div>'
            f'<div class="mana-proof-value"><bdi dir="ltr">{escape(total)}</bdi>'
            f'<span>{escape(tr(f"Shelf prices, {shopping_ui.file_day(cheapest)}", f"מחירי מדף, {shopping_ui.file_day(cheapest)}"))}</span></div>'
            '</section>'
        )
        st.button(tr("See the price comparison", "להשוואת מחירים"),
                  key="home-compare", type="tertiary", on_click=open_view, args=("demo", "prices"))


def _basket_preview(shopping: dict, cheapest: dict) -> None:
    total = price(cheapest["total"])
    name = shopping_ui.chain_name(cheapest)
    unknown = shopping["unknown"]
    saving_percent = shopping["saving_percent"]
    label = tr("Lowest known subtotal", "סכום חלקי ידוע הנמוך ביותר") if unknown else tr(
        "Lowest checkout total", "המחיר הנמוך ביותר בקופה"
    )
    summary = ""
    if saving_percent is not None:
        saving = price(shopping["saving"])
        summary = tr(
            f"{saving} ({saving_percent:g}%) below the three-chain average.",
            f"{saving} ({saving_percent:g}%) פחות מממוצע שלוש הרשתות.",
        )
    scope = tr("Comparison excludes items without prices.", "ההשוואה אינה כוללת מוצרים ללא מחיר.") if unknown else ""
    st.html(
        '<section class="mana-sample-basket">'
        f'<div><h2>{escape(label)}</h2><strong>{escape(total)}</strong></div>'
        f'<div><p class="mana-sample-store">{escape(name)}</p>'
        f'<p>{escape(summary)}</p><p class="mana-sample-scope">{escape(scope)}</p></div>'
        '</section>'
    )
