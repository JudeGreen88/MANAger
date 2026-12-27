"""The week's shopping list and chain ranking (rules 3 and 5-8)."""
from __future__ import annotations

import json
import math
from datetime import date
from pathlib import Path
from typing import Dict, Iterable, List, NamedTuple, Optional

from manager.catalogue import CHAINS, Ingredient
from manager.locations import Neighbourhood, distance_km, nearest_branch
from manager.product_map import Product

# Written by scripts/update_branch_prices.py from the chains' published price files.
PRICES_PATH = Path(__file__).resolve().parent.parent / "data" / "branch_prices.json"
MAX_PRICE_AGE_DAYS = 7


class Branch(NamedTuple):
    name: str
    file_date: date
    name_he: str = ""
    city_he: str = ""
    distance_km: Optional[float] = None  # straight line; None if no neighbourhood was given

    def is_stale(self, today: date) -> bool:
        return (today - self.file_date).days > MAX_PRICE_AGE_DAYS


class Prices(NamedTuple):
    # ingredient -> chain -> shekels for that chain's package, or per kg if sold by weight
    per_package: Dict[str, Dict[str, float]]
    branches: Dict[str, Branch]  # chain -> where the prices come from


class Item(NamedTuple):
    ingredient_id: str
    needed: float
    # chain -> whole packages, or kilograms if sold by weight; None if the chain has no product
    packages: Dict[str, Optional[float]]


class Comparison(NamedTuple):
    totals: Dict[str, float]  # chain -> shekels, cheapest first
    unknown: List[str]  # excluded from every chain's total
    baseline: float  # average of the chains

    @property
    def saving(self) -> float:
        return round(self.baseline - min(self.totals.values()), 2)


def load_prices(path: Path = PRICES_PATH, home: Optional[Neighbourhood] = None) -> Prices:
    """The last valid prices of each chain's branch nearest to `home`, however old (rule 5)."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    per_package: Dict[str, Dict[str, float]] = {}
    chosen = {}
    for chain in CHAINS:
        branch = nearest_branch(chain, home, data[chain])
        entry = data[chain][branch.store_id]
        for ingredient_id, price in entry["prices"].items():
            per_package.setdefault(ingredient_id, {})[chain] = price
        chosen[chain] = Branch(
            branch.name, date.fromisoformat(entry["file_date"]), branch.name_he, branch.city_he,
            None if home is None else round(distance_km(home, branch), 1))
    return Prices(per_package, chosen)


def packages(needed: float, product: Product) -> Optional[float]:
    """How much to buy: whole packages, or the exact amount if sold by weight."""
    if not product.item_code:
        return None
    count = needed / product.package_size
    return count if product.sold_by_weight else math.ceil(count - 1e-9)


def shopping_list(servings: Iterable[Dict[str, float]], people: int,
                  catalogue: Dict[str, Ingredient],
                  products: Dict[str, Dict[str, Product]]) -> List[Item]:
    """Sum all servings, drop pantry staples, round up to each chain's own packages."""
    needed: Dict[str, float] = {}
    for serving in servings:
        for ingredient_id, quantity in serving.items():
            needed[ingredient_id] = needed.get(ingredient_id, 0) + quantity * people
    return [
        Item(i, q, {c: packages(q, products[i][c]) for c in CHAINS})
        for i, q in sorted(needed.items())
        if not catalogue[i].pantry_staple
    ]


def price_of(item: Item, chain: str, prices: Prices) -> Optional[float]:
    each = prices.per_package.get(item.ingredient_id, {}).get(chain)
    count = item.packages[chain]
    return None if each is None or count is None else round(each * count, 2)


def compare(items: List[Item], prices: Prices) -> Comparison:
    unknown = [i.ingredient_id for i in items
               if any(price_of(i, c, prices) is None for c in CHAINS)]
    totals = {
        c: round(sum(price_of(i, c, prices) for i in items if i.ingredient_id not in unknown), 2)
        for c in CHAINS
    }
    ranked = dict(sorted(totals.items(), key=lambda kv: kv[1]))
    return Comparison(ranked, unknown, round(sum(totals.values()) / len(CHAINS), 2))
