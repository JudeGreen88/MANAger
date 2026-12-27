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
    "fish": ("Fish", "דגים"),
    "dairy_eggs": ("Dairy and eggs", "מוצרי חלב וביצים"),
    "protein": ("Plant proteins", "חלבון מהצומח"),
    "grains": ("Grains and bread", "דגנים ולחם"),
    "canned": ("Canned goods", "שימורים"),
    "spreads": ("Spreads", "ממרחים"),
    "sauces": ("Sauces", "רטבים"),
    "seeds_nuts": ("Nuts and seeds", "אגוזים וזרעים"),
    "pantry": ("Pantry", "מוצרי מזווה"),
    "other": ("Other items", "מוצרים נוספים"),
}

SAME_AISLE = {"fruit": "vegetables"}


def _day(chain: dict) -> str:
    return f"{date.fromisoformat(chain['file_date']):%d/%m/%Y}"


def item_label(item: dict, chain: str, chain_name: str) -> str:
    """One line of the list, for the chain the user picked."""
    offer = item["chains"][chain]
    unit = unit_label(item["unit"])
    need = f"{item['needed']:g} {unit}"
    if not offer["available"]:
        buy = tr(f"need {need}, no matching product at {chain_name}",
                 f"דרוש: {need}, אין מוצר מתאים ב{chain_name}")
    elif offer["sold_by_weight"]:
        buy = tr(f"about {need}, sold by weight", f"כ־{need}, נמכר במשקל")
    else:
        buy = f"{offer['packages']} × {offer['package_size']:g} {unit} " + tr(f"(need {need})", f"(דרוש: {need})")
    cost = tr("price unknown", "המחיר אינו ידוע") if offer["price"] is None else price(offer["price"])
    return f"{localized(item)} · {buy} · {cost}"


def shopping_screen(shopping: dict) -> None:
    items = shopping["items"]
    st.header(tr("Shopping and prices", "קניות והשוואת מחירים"))
    if not items:
        st.write(tr("There is nothing to buy: no recipe fits your answers yet.",
                    "רשימת הקניות ריקה כי עדיין לא נמצאו מתכונים שמתאימים להעדפות שלך."))
        return

    chains = shopping["chains"]
    names = {chain["id"]: tr(chain["name"], CHAINS_HE.get(chain["id"], chain["name"])) for chain in chains}
    st.info(tr(
        "Shelf prices from the price file each chain publishes for one branch, without promotions. "
        "For now everyone sees the Talpiot branches, not the branch nearest to you. The price at the till may differ.",
        "מחירי מדף מתוך קובץ המחירים שכל רשת מפרסמת לסניף אחד, ללא מבצעים. "
        "בשלב זה מוצגים לכולם סניפי תלפיות ולא הסניף הקרוב אליך. המחיר בקופה עשוי להיות שונה.",
    ))
    old = ", ".join(f"{names[chain['id']]} ({_day(chain)})" for chain in chains if chain["stale"])
    if old:
        st.warning(tr(f"These prices are more than 7 days old: {old}. No newer price file was loaded.",
                      f"המחירים האלה בני יותר משבעה ימים: {old}. לא נטען קובץ מחירים חדש יותר."))
    unknown = shopping["unknown"]
    if unknown:
        english = ", ".join(unknown)
        hebrew = ", ".join(shopping.get("unknown_he", unknown))
        st.info(tr(f"Items omitted from all totals because prices are unknown: {english}.",
                   f"מוצרים ללא מחיר שאינם נכללים בסכומים: {hebrew}."))

    st.subheader(tr("Compare the same basket", "השוואת אותו סל"))
    for rank, (column, chain) in enumerate(zip(st.columns(len(chains)), chains)):
        column.metric(
            names[chain["id"]], price(chain["total"]),
            help=tr("Lowest known total", "הסכום הידוע הנמוך ביותר") if rank == 0 else None,
        )
        column.caption(tr(f"{localized(chain, 'branch')}. Price file: {_day(chain)}",
                          f"{localized(chain, 'branch')}. קובץ מחירים: {_day(chain)}"))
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
    chain = st.radio(tr("Show packages and prices for", "הצגת אריזות ומחירים לפי רשת"), list(names),
                     format_func=names.__getitem__, horizontal=True, key="chain")
    progress = st.empty()
    grouped = defaultdict(list)
    for item in items:
        category = SAME_AISLE.get(item["category"], item["category"])
        grouped[category if category in AISLES else "other"].append(item)
    checked = 0
    for category, labels in AISLES.items():
        if not grouped[category]:
            continue
        with st.container(border=True):
            st.markdown(f"**{tr(*labels)}**")
            for item in grouped[category]:
                checked += st.checkbox(item_label(item, chain, names[chain]), key=f"buy_{item['id']}")
    progress.progress(checked / len(items), text=tr(
        f"{checked} of {len(items)} items checked", f"סומנו {checked} מתוך {len(items)} מוצרים",
    ))
    st.caption(tr("Oil, salt and spices are assumed to be at home.", "ההנחה היא שיש בבית שמן, מלח ותבלינים."))
