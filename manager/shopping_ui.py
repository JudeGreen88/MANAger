"""Streamlit screen: chain ranking and the check-off shopping list."""
from __future__ import annotations

from datetime import date
from typing import Dict, List

import streamlit as st

from manager import shopping
from manager.catalogue import Ingredient
from manager.profile import Profile

CHAIN_NAMES = {"shufersal": "Shufersal", "rami_levy": "Rami Levy", "osher_ad": "Osher Ad"}


def shopping_screen(servings: List[Dict[str, float]], profile: Profile,
                    catalogue: Dict[str, Ingredient]) -> None:
    prices = shopping.load_prices()
    items = shopping.shopping_list(servings, profile.people, catalogue)
    st.header("Shopping and prices")
    if not items:
        st.write("There is nothing to buy: no recipe fits your answers yet.")
        return
    result = shopping.compare(items, prices)
    st.warning(
        f"Test data: these prices are invented, not from any store. Price date: "
        f"{prices.price_date:%d/%m/%Y}. Branches and distances are not chosen yet."
    )
    if shopping.is_stale(prices, date.today()):
        st.warning("Warning: these prices are more than 7 days old.")
    if result.unknown:
        st.info(
            f"{len(result.unknown)} item(s) have an unknown price and are left out of every "
            "total: " + ", ".join(catalogue[i].name_en for i in result.unknown) + "."
        )

    st.subheader("Chains, cheapest first")
    st.markdown("\n".join(
        f"{n}. {CHAIN_NAMES[c]}: ₪{total:.2f}" + (" (cheapest)" if n == 1 else "")
        for n, (c, total) in enumerate(result.totals.items(), 1)
    ))
    cheapest = min(result.totals.values())
    st.text(f"Saving against the three-chain average (₪{result.baseline:.2f}): ₪{result.saving:.2f}")
    ceiling = profile.budget_ceiling()
    if cheapest > ceiling:
        st.error(
            f"Error: the plan does not fit your budget. The cheapest basket is ₪{cheapest:.2f} "
            f"and your ceiling is ₪{ceiling:g}. Raise the budget or plan fewer meals."
        )
    else:
        partial = " The unknown-price items are not included." if result.unknown else ""
        st.success(f"Within your budget ceiling of ₪{ceiling:g}.{partial}")

    st.subheader("Shopping list")
    chain = st.radio("Show prices for", list(result.totals), format_func=CHAIN_NAMES.get,
                     horizontal=True, key="chain")
    for item in items:
        ingredient = catalogue[item.ingredient_id]
        price = shopping.price_of(item, chain, prices)
        if item.ingredient_id in result.unknown:
            price_text = "price unknown"
        else:
            price_text = f"₪{price:.2f}"
        st.checkbox(
            f"{ingredient.name_en}: {item.packages} × {ingredient.package_size:g} "
            f"{ingredient.package_unit} (need {item.needed:g}) · {price_text}",
            key=f"buy_{item.ingredient_id}",
        )
    st.caption("Oil and salt are not listed: they are assumed to be at home.")
