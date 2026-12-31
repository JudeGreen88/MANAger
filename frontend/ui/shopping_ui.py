"""Chain ranking and the grouped check-off shopping list."""
from __future__ import annotations

from collections import defaultdict
from datetime import date
from html import escape
from urllib.parse import urlencode

import streamlit as st

import api_client as api
from ui.i18n import localized, option, price, tr, unit_label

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


def file_day(chain: dict) -> str:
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


def shopping_screen(shopping: dict, token: str | None = None) -> None:
    st.header(tr("Shopping and prices", "קניות והשוואת מחירים"))
    if not shopping["items"]:
        st.write(tr("There is nothing to buy: no recipe fits your answers yet.",
                    "רשימת הקניות ריקה כי עדיין לא נמצאו מתכונים שמתאימים להעדפות שלך."))
        return
    compare_screen(shopping)
    checklist_screen(shopping, token=token)


def chain_name(chain: dict) -> str:
    return tr(chain["name"], CHAINS_HE.get(chain["id"], chain["name"]))


def _distance(chain: dict) -> str:
    km = f"{chain['distance_km']:.1f}"
    return tr(f"about {km} km in a straight line", f"כ־{km} ק״מ בקו אווירי")


def _map_link(chain: dict) -> str:
    """Google Maps directions to the branch; the user's own area is never in the link."""
    return "https://www.google.com/maps/dir/?" + urlencode(
        {"api": 1, "destination": f"{chain['branch_he']}, {chain['city_he']}"})


def _located(shopping: dict) -> bool:
    return all(chain["distance_km"] is not None for chain in shopping["chains"])


def _area_note(shopping: dict) -> None:
    if not _located(shopping):
        st.info(tr("You have not chosen a neighbourhood yet, so these are the Talpiot branches. "
                   "Choose one in the Profile tab, under Change my answers.",
                   "עדיין לא בחרת שכונה, ולכן מוצגים סניפי תלפיות. "
                   "אפשר לבחור שכונה בלשונית הפרופיל, בכפתור שינוי התשובות."))


def has_prices(shopping: dict) -> bool:
    return len(shopping["unknown"]) < len(shopping["items"])


def _chain_ranking(shopping: dict) -> None:
    best = tr("Lowest known subtotal", "הסכום החלקי הנמוך ביותר") if shopping["unknown"] else tr(
        "Lowest checkout total", "המחיר הנמוך ביותר בקופה"
    )
    rows = []
    for rank, chain in enumerate(shopping["chains"]):
        badge = f'<small class="mana-rank-label">{escape(best)}</small>' if rank == 0 else ""
        branch = tr(f"{localized(chain, 'branch')}. Price file: {file_day(chain)}",
                    f"{localized(chain, 'branch')}. קובץ מחירים: {file_day(chain)}")
        if chain["distance_km"] is not None:
            branch = f"{_distance(chain)} · {branch}"
        rows.append(
            f'<li class="mana-rank-row{" mana-rank-best" if rank == 0 else ""}">'
            f'<div><strong>{escape(chain_name(chain))}</strong>{badge}'
            f'<small class="mana-rank-branch">{escape(branch)}</small></div>'
            f'<bdi class="mana-rank-price" dir="ltr">{escape(price(chain["total"]))}</bdi></li>'
        )
    st.html(f'<ol class="mana-rank-list">{"".join(rows)}</ol>')


def _budget_message(shopping: dict) -> None:
    ceiling = price(shopping["budget_ceiling"])
    total = price(shopping["chains"][0]["total"])
    if shopping["over_budget"]:
        st.error(tr(f"The cheapest basket is {total} and your budget ceiling is {ceiling}. Raise the budget or plan fewer meals.",
                    f"הסל הזול ביותר עולה {total} ותקרת התקציב שלך היא {ceiling}. אפשר להגדיל את התקציב או לתכנן פחות ארוחות."))
    elif shopping["unknown"]:
        st.info(tr(f"The known subtotal fits the {ceiling} budget ceiling. Some prices are missing.",
                   f"סכום המחירים הידועים נמצא מתחת לתקרה של {ceiling}. חלק מהמחירים חסרים."))
    else:
        st.success(tr(f"Within your budget ceiling of {ceiling}.", f"הסל נמצא מתחת לתקרת התקציב שלך, {ceiling}."))


def _personal_saving(shopping: dict) -> None:
    """The basket against what the user said they spend today, with everything the basket leaves out."""
    spend = shopping["current_spend"]
    if not spend:
        return
    less = shopping["below_current_spend"]
    amount = price(abs(less))
    whole_week = not shopping["not_covered"] and not shopping["unknown"]
    if less <= 0:
        headline = tr(f"This basket costs {amount} more than you spend on food in a week now.",
                      f"הסל הזה יקר ב־{amount} ממה שהוצאת עד היום על אוכל בשבוע.") if less else tr(
                      "This basket costs the same as you spend on food in a week now.",
                      "הסל הזה עולה בדיוק כמו ההוצאה השבועית שלך על אוכל כיום.")
    elif whole_week:
        headline = tr(f"You could save about {amount} this week.", f"אפשר לחסוך השבוע בערך {amount}.")
    else:
        headline = tr(f"This basket is {amount} below what you spend on food in a week now.",
                      f"הסל הזה זול ב־{amount} מההוצאה השבועית שלך על אוכל כיום.")
    left_out = [option(meal).lower() for meal in shopping["not_covered"]]
    if shopping["unknown"]:
        left_out.append(tr("items without a price", "מוצרים ללא מחיר"))
    left_out.append(tr("oil, salt, sugar and spices", "שמן, מלח, סוכר ותבלינים"))
    left_out.append(tr("food you buy outside this list", "אוכל שקונים מחוץ לרשימה"))
    details = tr(f"You told us you spend {price(spend)} a week now. Not in the basket: {'; '.join(left_out)}.",
                 f"לפי התשובה שלך, ההוצאה השבועית היא {price(spend)}. לא כלול בסל: {'; '.join(left_out)}.")
    if less > 0 and not whole_week:
        details += tr(" Your real saving will be smaller.", " החיסכון בפועל יהיה קטן יותר.")
    if shopping["people"] > 1:
        details += tr(f" The basket is for {shopping['people']} people.", f" הסל מיועד ל־{shopping['people']} אנשים.")
    with st.container(border=True, key="personal-saving"):
        st.markdown(f"**{headline}**")
        st.caption(details)


def where_to_buy(shopping: dict) -> None:
    """Short answer for the weekly plan; the details are in the shopping tab."""
    if not has_prices(shopping):
        return
    st.subheader(tr("Where to buy this week", "איפה לקנות השבוע"))
    _area_note(shopping)
    _chain_ranking(shopping)
    _budget_message(shopping)
    _personal_saving(shopping)


def compare_screen(shopping: dict, *, demo: bool = False) -> None:
    chains = shopping["chains"]
    st.info(tr(
        "Shelf prices from the price file each chain publishes for each branch, without promotions. "
        "The price at the till may differ.",
        "מחירי מדף מתוך קובץ המחירים שכל רשת מפרסמת לכל סניף, ללא מבצעים. "
        "המחיר בקופה עשוי להיות שונה.",
    ))
    if _located(shopping):
        st.caption(tr(
            "Each chain is priced at its nearest branch that sells most of the products in our catalogue. "
            "Distances are from the centre of your neighbourhood. Positions: © OpenStreetMap contributors.",
            "המחיר של כל רשת הוא מהסניף הקרוב שמוכר את רוב המוצרים בקטלוג שלנו. "
            "המרחק נמדד ממרכז השכונה שלך. מיקומים: © OpenStreetMap contributors.",
        ))
    elif not demo:
        _area_note(shopping)
    old = ", ".join(f"{chain_name(chain)} ({file_day(chain)})" for chain in chains if chain["stale"])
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
    if not has_prices(shopping):
        st.info(tr("There are no prices to compare for this basket.", "אין מחירים להשוואה עבור הסל הזה."))
        return
    _chain_ranking(shopping)
    cheapest = chains[0]
    name = chain_name(cheapest)
    st.caption(tr(
        f"{name} has the lowest known total, {price(shopping['saving'])} below the chain average.",
        f"הסכום הידוע הנמוך ביותר הוא של {name}, חיסכון של {price(shopping['saving'])} לעומת ממוצע הרשתות.",
    ))
    if not demo:
        _budget_message(shopping)


def _save_checked(items: list, token: str) -> None:
    """Runs when a box is pressed. Sends every checked item, so the next press repairs a failed one."""
    state = st.session_state
    for item in items:
        item["checked"] = state.get(f"buy_{item['id']}", item["checked"])
    state.pop("check_error", None)
    try:
        api.call("PUT", "/plan/checked", token, {"items": [item["id"] for item in items if item["checked"]]})
    except api.ApiError as error:  # raised again by checklist_screen: here nothing would catch it
        state.check_error = error


def checklist_screen(shopping: dict, *, key_prefix: str = "", token: str | None = None) -> None:
    """The list to use in the store. With a token, the checked items are saved."""
    items = shopping["items"]
    st.subheader(tr("Shopping list", "רשימת קניות"))
    if not items:
        st.write(tr("There are no items to buy.", "אין מוצרים לקנייה."))
        return
    names = {chain["id"]: chain_name(chain) for chain in shopping["chains"]}
    chain = st.radio(tr("Show packages and prices for", "הצגת אריזות ומחירים לפי רשת"), list(names),
                     format_func=names.__getitem__, horizontal=True, key=f"{key_prefix}chain")
    selected = next(entry for entry in shopping["chains"] if entry["id"] == chain)
    if has_prices(shopping):
        summary_label = tr("Known subtotal", "סכום חלקי ידוע") if shopping["unknown"] else tr(
            "Checkout total", "סך הכול בקופה"
        )
        st.caption(f"{summary_label} · {price(selected['total'])}")
    else:
        st.caption(tr("No total available", "אין סכום זמין"))
    where = localized(selected, "branch")
    if selected["distance_km"] is not None:
        where += f" · {_distance(selected)}"
    st.text(where)
    st.link_button(tr("Directions in Google Maps (new tab)", "מסלול ב־Google Maps (לשונית חדשה)"), _map_link(selected))
    error = st.session_state.pop("check_error", None) if token else None
    if isinstance(error, api.SessionExpired):
        raise error
    if error:
        st.error(tr("Your last check mark was not saved. Check the connection. It is saved with the next item you check.",
                    "הסימון האחרון לא נשמר. יש לבדוק את החיבור. הוא יישמר עם המוצר הבא שתסמנו."))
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
                key = f"{key_prefix}buy_{item['id']}"
                if token:
                    st.session_state.setdefault(key, item["checked"])
                checked += st.checkbox(
                    item_label(item, chain, names[chain]), key=key,
                    on_change=_save_checked if token else None, args=(items, token) if token else None)
    progress.progress(checked / len(items), text=tr(
        f"{checked} of {len(items)} items checked", f"סומנו {checked} מתוך {len(items)} מוצרים",
    ))
    st.caption(tr("Oil, salt and spices are assumed to be at home.", "ההנחה היא שיש בבית שמן, מלח ותבלינים."))
