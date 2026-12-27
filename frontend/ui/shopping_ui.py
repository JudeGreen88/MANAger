"""Streamlit screen: chain ranking and the check-off shopping list."""
from __future__ import annotations

from datetime import date

import streamlit as st


def _day(chain: dict) -> str:
    return f"{date.fromisoformat(chain['file_date']):%d/%m/%Y}"


def item_label(item: dict, chain: str, chain_name: str) -> str:
    """One line of the list, for the chain the user picked."""
    offer = item["chains"][chain]
    need = f"{item['needed']:g} {item['unit']}"
    if not offer["available"]:
        buy = f"need {need}, no matching product at {chain_name}"
    elif offer["sold_by_weight"]:
        buy = f"about {need}, sold by weight"
    else:
        buy = f"{offer['packages']} × {offer['package_size']:g} {item['unit']} (need {need})"
    price = "price unknown" if offer["price"] is None else f"₪{offer['price']:.2f}"
    return f"{item['name']}: {buy} · {price}"


def shopping_screen(shopping: dict) -> None:
    items = shopping["items"]
    st.header("Shopping and prices")
    if not items:
        st.write("There is nothing to buy: no recipe fits your answers yet.")
        return
    chains = shopping["chains"]
    st.info(
        "Shelf prices from the price file each chain publishes for one branch, without "
        "promotions. For now everyone sees the Talpiot branches, not the branch nearest to you. "
        "The price at the till may differ."
    )
    old = [f"{c['name']} ({_day(c)})" for c in chains if c["stale"]]
    if old:
        st.warning("Warning: these prices are more than 7 days old: " + ", ".join(old)
                   + ". No newer price file was loaded.")
    unknown = shopping["unknown"]
    if unknown:
        st.info(
            f"{len(unknown)} item(s) have an unknown price and are left out of every "
            "total: " + ", ".join(unknown) + "."
        )

    st.subheader("Chains, cheapest first")
    st.markdown("\n".join(
        f"{n}. **{c['name']}: ₪{c['total']:.2f}**" + (" (cheapest)" if n == 1 else "")
        + f"  \n   {c['branch']}. Price file: {_day(c)}"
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
    chain = st.radio("Show packages and prices for", list(names), format_func=names.get,
                     horizontal=True, key="chain")
    for item in items:
        st.checkbox(item_label(item, chain, names[chain]), key=f"buy_{item['id']}")
    st.caption("Oil, salt and spices are not listed: they are assumed to be at home.")
