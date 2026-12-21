"""Streamlit screen: chain ranking and the check-off shopping list."""
from __future__ import annotations

from datetime import date

import streamlit as st


def shopping_screen(shopping: dict) -> None:
    items = shopping["items"]
    st.header("Shopping and prices")
    if not items:
        st.write("There is nothing to buy: no recipe fits your answers yet.")
        return
    price_date = date.fromisoformat(shopping["price_date"])
    st.warning(
        f"Test data: these prices are invented, not from any store. Price date: "
        f"{price_date:%d/%m/%Y}. Branches and distances are not chosen yet."
    )
    if shopping["stale"]:
        st.warning("Warning: these prices are more than 7 days old.")
    unknown = shopping["unknown"]
    if unknown:
        st.info(
            f"{len(unknown)} item(s) have an unknown price and are left out of every "
            "total: " + ", ".join(unknown) + "."
        )

    st.subheader("Chains, cheapest first")
    chains = shopping["chains"]
    st.markdown("\n".join(
        f"{n}. {c['name']}: ₪{c['total']:.2f}" + (" (cheapest)" if n == 1 else "")
        for n, c in enumerate(chains, 1)
    ))
    st.text(f"Saving against the three-chain average (₪{shopping['baseline']:.2f}): "
            f"₪{shopping['saving']:.2f}")
    ceiling = shopping["budget_ceiling"]
    if shopping["over_budget"]:
        st.error(
            f"Error: the plan does not fit your budget. The cheapest basket is "
            f"₪{chains[0]['total']:.2f} and your ceiling is ₪{ceiling:g}. "
            "Raise the budget or plan fewer meals."
        )
    else:
        partial = " The unknown-price items are not included." if unknown else ""
        st.success(f"Within your budget ceiling of ₪{ceiling:g}.{partial}")

    st.subheader("Shopping list")
    names = {c["id"]: c["name"] for c in chains}
    chain = st.radio("Show prices for", list(names), format_func=names.get,
                     horizontal=True, key="chain")
    for item in items:
        price = item["prices"][chain]
        price_text = "price unknown" if price is None else f"₪{price:.2f}"
        st.checkbox(
            f"{item['name']}: {item['packages']} × {item['package_size']:g} "
            f"{item['unit']} (need {item['needed']:g}) · {price_text}",
            key=f"buy_{item['id']}",
        )
    st.caption("Oil and salt are not listed: they are assumed to be at home.")
