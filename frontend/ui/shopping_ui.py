"""Chain ranking and the grouped check-off shopping list."""
from __future__ import annotations

from collections import defaultdict
from datetime import date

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
    items = shopping["items"]
    st.header(tr("Shopping and prices", "קניות והשוואת מחירים"))
    if not items:
        st.write(tr("There is nothing to buy: no recipe fits your answers yet.",
                    "רשימת הקניות ריקה כי עדיין לא נמצאו מתכונים שמתאימים להעדפות שלך."))
        return

    price_date = date.fromisoformat(shopping["price_date"]).strftime("%d/%m/%Y")
    if shopping["is_test_data"]:
        st.warning(tr(
            f"Test data: prices are fictional. Reference date: {price_date}.",
            f"נתוני בדיקה: המחירים להמחשה בלבד. תאריך ייחוס: {price_date}.",
        ))
    else:
        st.caption(tr(f"Price date: {price_date}.", f"תאריך המחירים: {price_date}."))
    if shopping["stale"]:
        st.warning(tr("These prices are more than 7 days old.", "המחירים בני יותר משבעה ימים."))
    unknown = shopping["unknown"]
    if unknown:
        english = ", ".join(unknown)
        hebrew = ", ".join(shopping.get("unknown_he", unknown))
        st.info(tr(f"Items omitted from all totals because prices are unknown: {english}.",
                   f"מוצרים ללא מחיר שאינם נכללים בסכומים: {hebrew}."))

    chains = shopping["chains"]
    names = {chain["id"]: tr(chain["name"], CHAINS_HE.get(chain["id"], chain["name"])) for chain in chains}
    st.subheader(tr("Compare the same basket", "השוואת אותו סל"))
    for rank, (column, chain) in enumerate(zip(st.columns(len(chains)), chains)):
        column.metric(
            names[chain["id"]], price(chain["total"]),
            help=tr("Lowest known total", "הסכום הידוע הנמוך ביותר") if rank == 0 else None,
        )
    cheapest = chains[0]
    st.caption(tr(
        f"{names[cheapest['id']]} has the lowest known total, {price(shopping['saving'])} below the chain average.",
        f"הסכום הידוע הנמוך ביותר הוא של {names[cheapest['id']]}, חיסכון של {price(shopping['saving'])} לעומת ממוצע הרשתות.",
    ))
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

    st.subheader(tr("Shopping list", "רשימת קניות"))
    chain = st.radio(tr("Show prices for", "הצגת מחירים לפי רשת"), list(names),
                     format_func=names.__getitem__, horizontal=True, key="chain")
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
                    f"{localized(item)} · {packages} ({needed}) · {displayed_price}", key=f"buy_{item['id']}",
                )
    progress.progress(checked / len(items), text=tr(
        f"{checked} of {len(items)} items checked", f"סומנו {checked} מתוך {len(items)} מוצרים",
    ))
    st.caption(tr("Oil and salt are assumed to be at home.", "ההנחה היא שיש בבית שמן ומלח."))
