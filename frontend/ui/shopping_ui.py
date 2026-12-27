"""Chain ranking and the grouped check-off shopping list."""
from __future__ import annotations

from collections import defaultdict
from datetime import date
from html import escape

import streamlit as st

from ui.i18n import localized, price, tr, unit_label

CHAINS_HE = {"rami_levy": "רמי לוי", "shufersal": "שופרסל", "osher_ad": "אושר עד"}
AISLES = {
    "vegetables": ("Produce", "ירקות ופירות"),
    "meat": ("Meat", "בשר"),
    "dairy_eggs": ("Dairy and eggs", "מוצרי חלב וביצים"),
    "protein": ("Plant proteins", "חלבון מהצומח"),
    "grains": ("Grains and bread", "דגנים ולחם"),
    "canned": ("Canned goods", "שימורים"),
    "spreads": ("Spreads", "ממרחים"),
    "pantry": ("Pantry", "מוצרי מזווה"),
    "other": ("Other items", "מוצרים נוספים"),
}


def shopping_screen(shopping: dict) -> None:
    st.header(tr("Shopping and prices", "קניות והשוואת מחירים"))
    if not shopping["items"]:
        st.write(tr("There is nothing to buy: no recipe fits your answers yet.",
                    "רשימת הקניות ריקה כי עדיין לא נמצאו מתכונים שמתאימים להעדפות שלך."))
        return
    compare_screen(shopping)
    checklist_screen(shopping)


def chain_name(chain: dict) -> str:
    return tr(chain["name"], CHAINS_HE.get(chain["id"], chain["name"]))


def _chain_ranking(chains: list[dict], *, partial: bool) -> None:
    best = tr("Lowest known subtotal", "הסכום החלקי הנמוך ביותר") if partial else tr(
        "Lowest checkout total", "המחיר הנמוך ביותר בקופה"
    )
    rows = []
    for rank, chain in enumerate(chains):
        badge = f'<small class="mana-rank-label">{escape(best)}</small>' if rank == 0 else ""
        rows.append(
            f'<li class="mana-rank-row{" mana-rank-best" if rank == 0 else ""}">'
            f'<div><strong>{escape(chain_name(chain))}</strong>{badge}</div>'
            f'<bdi class="mana-rank-price" dir="ltr">{escape(price(chain["total"]))}</bdi></li>'
        )
    st.html(f'<ol class="mana-rank-list">{"".join(rows)}</ol>')


def compare_screen(shopping: dict, *, demo: bool = False) -> None:
    price_date = date.fromisoformat(shopping["price_date"]).strftime("%d/%m/%Y")
    if demo:
        st.caption(tr("Example prices for the same basket at all three chains.",
                      "מחירים לדוגמה לאותו סל בשלוש הרשתות."))
    elif shopping["is_test_data"]:
        st.warning(tr(
            f"Test data: prices are fictional. Reference date: {price_date}.",
            f"נתוני בדיקה: המחירים להמחשה בלבד. תאריך ייחוס: {price_date}.",
        ))
    else:
        st.caption(tr(f"Price date: {price_date}.", f"תאריך המחירים: {price_date}."))
    if shopping["stale"] and not demo:
        st.warning(tr("These prices are more than 7 days old.", "המחירים בני יותר משבעה ימים."))
    unknown = shopping["unknown"]
    if unknown:
        english = ", ".join(unknown)
        hebrew = ", ".join(shopping.get("unknown_he", unknown))
        st.info(tr(f"Items omitted from all totals because prices are unknown: {english}.",
                   f"מוצרים ללא מחיר שאינם נכללים בסכומים: {hebrew}."))

    chains = shopping["chains"]
    st.subheader(tr("Compare the same basket", "השוואת אותו סל"))
    if len(unknown) == len(shopping["items"]):
        st.info(tr("There are no prices to compare for this basket.", "אין מחירים להשוואה עבור הסל הזה."))
        return
    _chain_ranking(chains, partial=bool(unknown))
    cheapest = chains[0]
    name = chain_name(cheapest)
    st.caption(tr(
        f"{name} has the lowest known total, {price(shopping['saving'])} below the chain average.",
        f"הסכום הידוע הנמוך ביותר הוא של {name}, חיסכון של {price(shopping['saving'])} לעומת ממוצע הרשתות.",
    ))
    if demo:
        return
    ceiling = price(shopping["budget_ceiling"])
    total = price(cheapest["total"])
    if shopping["over_budget"]:
        st.error(tr(f"The cheapest basket is {total} and your budget ceiling is {ceiling}. Raise the budget or plan fewer meals.",
                    f"הסל הזול ביותר עולה {total} ותקרת התקציב שלך היא {ceiling}. אפשר להגדיל את התקציב או לתכנן פחות ארוחות."))
    elif unknown:
        st.info(tr(f"The known subtotal fits the {ceiling} budget ceiling. Some prices are missing.",
                   f"סכום המחירים הידועים נמצא מתחת לתקרה של {ceiling}. חלק מהמחירים חסרים."))
    else:
        st.success(tr(f"Within your budget ceiling of {ceiling}.", f"הסל נמצא מתחת לתקרת התקציב שלך, {ceiling}."))


def checklist_screen(shopping: dict, *, key_prefix: str = "") -> None:
    items = shopping["items"]
    st.subheader(tr("Shopping list", "רשימת קניות"))
    if not items:
        st.write(tr("There are no items to buy.", "אין מוצרים לקנייה."))
        return
    names = {chain["id"]: chain_name(chain) for chain in shopping["chains"]}
    chain = st.radio(tr("Show prices for", "הצגת מחירים לפי רשת"), list(names),
                     format_func=names.__getitem__, horizontal=True, key=f"{key_prefix}chain")
    selected = next(entry for entry in shopping["chains"] if entry["id"] == chain)
    summary_label = tr("Known subtotal", "סכום חלקי ידוע") if shopping["unknown"] else tr(
        "Checkout total", "סך הכול בקופה"
    )
    st.caption(f"{summary_label} · {price(selected['total'])}")
    progress = st.empty()
    grouped = defaultdict(list)
    for item in items:
        category = item.get("category", "other")
        grouped[category if category in AISLES else "other"].append(item)
    checked = 0
    for category, labels in AISLES.items():
        if not grouped[category]:
            continue
        with st.container(border=True):
            st.markdown(f"**{tr(*labels)}**")
            for item in grouped[category]:
                cost = item["prices"][chain]
                displayed_price = tr("Price unknown", "המחיר אינו ידוע") if cost is None else price(cost)
                unit = unit_label(item["unit"])
                packages = f"{item['packages']} × {item['package_size']:g} {unit}"
                needed = tr(f"need {item['needed']:g}", f"דרוש: {item['needed']:g}")
                checked += st.checkbox(
                    f"{localized(item)} · {packages} ({needed}) · {displayed_price}", key=f"{key_prefix}buy_{item['id']}",
                )
    progress.progress(checked / len(items), text=tr(
        f"{checked} of {len(items)} items checked", f"סומנו {checked} מתוך {len(items)} מוצרים",
    ))
    st.caption(tr("Oil and salt are assumed to be at home.", "ההנחה היא שיש בבית שמן ומלח."))
