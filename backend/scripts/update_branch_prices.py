"""Refresh data/branch_prices.json, the prices the app shows.

    ../.venv-prices/bin/python -m scripts.update_branch_prices     (from backend/)

Downloads each branch's newest price file and keeps only the products in
data/product_map.csv. A chain whose file is missing, too old or incomplete keeps
its last valid prices and their date (rule 5). Setup: fetch_branch_prices.py.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Dict, List, NamedTuple

from manager.product_map import Product, load_map
from manager.shopping import PRICES_PATH
from scripts.check_product_map import problems, unusable
from scripts.fetch_branch_prices import BRANCHES, CACHE, Branch, fetch

MIN_SHARE = 0.8  # of the chain's mapped products; fewer means an incomplete file


class Extract(NamedTuple):
    prices: Dict[str, float]  # ingredient -> shekels per package, or per kg
    notes: List[str]  # for a person to look at


def extract(products: List[Product], items: Dict[str, object], file_date: date) -> Extract:
    """Prices of one chain's mapped products; a doubtful product gets no price."""
    prices, notes = {}, []
    mapped = [p for p in products if p.item_code]
    for product in mapped:
        item = items.get(product.item_code)
        if not unusable(product, item):
            prices[product.ingredient_id] = float(item.price)
        notes += [f"{product.ingredient_id} ({product.item_code}): {problem}"
                  + ("" if product.ingredient_id in prices else " -> price unknown")
                  for problem in problems(product, items, file_date)]
    if len(prices) < MIN_SHARE * len(mapped):
        raise ValueError(f"only {len(prices)} of {len(mapped)} mapped products have a usable price")
    return Extract(prices, notes)


def update(library, today: date, path: Path = PRICES_PATH, cache: Path = CACHE,
           branches: tuple = BRANCHES) -> List[str]:
    """Write the new prices and return the chains that kept their old ones."""
    saved = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    products = load_map()
    failed = []
    for branch in branches:
        try:
            saved[branch.chain] = _entry(branch, library, today, cache, products, saved)
        except Exception as error:  # one chain failing must not stop the others
            failed.append(branch.chain)
            kept = saved.get(branch.chain, {}).get("file_date", "nothing")
            print(f"FAIL {branch.name}: {type(error).__name__}: {error}\n     keeping: {kept}")
    partial = path.with_name(path.name + ".part")
    partial.write_text(json.dumps(saved, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    partial.replace(path)
    return failed


def _entry(branch: Branch, library, today: date, cache: Path, products: List[Product],
           saved: dict) -> dict:
    result = fetch(branch, library, today, cache)
    old = saved.get(branch.chain)
    if old and date.fromisoformat(old["file_date"]) > result.file_date:
        raise ValueError(f"the newest file ({result.file_date}) is older than the saved prices")
    items = {i.item_code: i for i in library.parse(result.path.read_bytes()).items}
    found = extract([p for p in products if p.chain == branch.chain], items, result.file_date)
    print(f"OK   {branch.name}: {len(found.prices)} prices, file date {result.file_date}")
    for note in found.notes:
        print(f"     CHECK {note}")
    return {"branch": branch.name, "branch_he": branch.name_he, "store_id": branch.store_id,
            "file_date": result.file_date.isoformat(), "file": result.path.name,
            "prices": found.prices}


def main() -> None:
    try:
        import israeli_prices
    except ImportError:
        raise SystemExit("israeli-prices is not installed; see fetch_branch_prices.py.")
    failed = update(israeli_prices, date.today())
    if failed:
        raise SystemExit(f"Not updated: {', '.join(failed)}.")


if __name__ == "__main__":
    main()
