"""Check data/product_map.csv against the saved branch price files.

    ../.venv-prices/bin/python -m scripts.fetch_branch_prices     (from backend/)
    ../.venv-prices/bin/python -m scripts.check_product_map

The map links each catalogue ingredient to one product per chain. A person
reviews it; this script only catches what a file can show: a code that is gone,
has no price, changed name or size, or has not been sold for a while.
update_branch_prices.py runs the same checks before the app gets new prices.
"""
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
from typing import Dict, List

from manager.catalogue import CHAINS
from manager.locations import default_branch
from manager.product_map import Product, load_map

DATA = Path(__file__).resolve().parent.parent / "data"
MAX_DAYS_UNSOLD = 14  # working assumption: longer usually means not on the shelf


def file_size(item) -> float:
    """The quantity in the file, in grams or ml when it is given in kg or litres."""
    unit = item.unit_of_measure or ""
    big = "קילו" in unit or 'ק"ג' in unit or ("ליטר" in unit and "מיל" not in unit)
    return float(item.quantity or 0) * (1000 if big else 1)


def unusable(product: Product, item) -> List[str]:
    """Why the price in the file must not be used for this product."""
    if item is None:
        return ["the code is not in the file"]
    found = []
    if not item.price or item.price < 0:
        found.append("no price")
    if bool(item.is_weighted) != product.sold_by_weight:
        found.append("sold by weight in one place and by package in the other")
    # A note is required wherever our size differs from the file (drained weight, units).
    if (not product.sold_by_weight and not product.note
            and file_size(item) != product.package_size):
        found.append(f"the file says {file_size(item):g}, the map {product.package_size:g}")
    return found


def problems(product: Product, items: Dict[str, object], file_date: date) -> List[str]:
    """Everything a person should look at for one mapped product."""
    if not product.item_code:
        return []
    item = items.get(product.item_code)
    found = unusable(product, item)
    if item is None:
        return found
    if " ".join(item.name.split()) != product.name_in_file:
        found.append(f"the name is now '{item.name}'")
    sold = item.last_sale_time
    if sold and sold.date() < file_date - timedelta(days=MAX_DAYS_UNSOLD):
        found.append(f"last sold {sold.date()}")
    return found


def main() -> None:
    try:
        import israeli_prices
    except ImportError:
        raise SystemExit("israeli-prices is not installed; see fetch_branch_prices.py.")

    products = load_map()
    bad = 0
    for chain in CHAINS:
        store = default_branch(chain).store_id  # the branch the map was made from
        files = sorted((DATA / "prices_cache" / chain).glob(f"*-{store}-*.gz"),
                       key=lambda p: p.name.split("-")[-2:])
        if not files:
            raise SystemExit(f"No saved file for {chain}; run fetch_branch_prices first.")
        stamp = files[-1].name.split("-")[-2]
        file_date = date(int(stamp[:4]), int(stamp[4:6]), int(stamp[6:8]))
        items = {i.item_code: i for i in israeli_prices.parse(files[-1].read_bytes()).items}
        mine = [p for p in products if p.chain == chain]
        for product in mine:
            for problem in problems(product, items, file_date):
                bad += 1
                print(f"CHECK {chain} {product.ingredient_id} ({product.item_code}): {problem}")
        missing = [p.ingredient_id for p in mine if not p.item_code]
        print(f"{chain}: {len(mine) - len(missing)} mapped, file date {file_date}"
              + (f"; not in this branch: {', '.join(missing)}" if missing else ""))
    if bad:
        raise SystemExit(f"{bad} thing(s) to check.")


if __name__ == "__main__":
    main()
