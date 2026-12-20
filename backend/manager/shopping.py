"""The week's shopping list and chain ranking (rules 3 and 6-8), test prices."""
from __future__ import annotations

import json
import math
from datetime import date
from pathlib import Path
from typing import Dict, Iterable, List, NamedTuple, Optional

from manager.catalogue import CHAINS, Ingredient

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "test_prices.json"
MAX_PRICE_AGE_DAYS = 7


class Prices(NamedTuple):
    per_package: Dict[str, Dict[str, float]]  # ingredient -> chain -> shekels
    price_date: date
    is_test_data: bool


class Item(NamedTuple):
    ingredient_id: str
    needed: float
    packages: int


class Comparison(NamedTuple):
    totals: Dict[str, float]  # chain -> shekels, cheapest first
    unknown: List[str]  # excluded from every chain's total
    baseline: float  # average of the chains

    @property
    def saving(self) -> float:
        return round(self.baseline - min(self.totals.values()), 2)


def load_prices(path: Path = DEFAULT_PATH) -> Prices:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return Prices(data["prices"], date.fromisoformat(data["price_date"]), data["is_test_data"])


def is_stale(prices: Prices, today: date) -> bool:
    return (today - prices.price_date).days > MAX_PRICE_AGE_DAYS


def shopping_list(servings: Iterable[Dict[str, float]], people: int,
                  catalogue: Dict[str, Ingredient]) -> List[Item]:
    """Sum all servings, drop pantry staples, round up to whole packages."""
    needed: Dict[str, float] = {}
    for serving in servings:
        for ingredient_id, quantity in serving.items():
            needed[ingredient_id] = needed.get(ingredient_id, 0) + quantity * people
    return [
        Item(i, q, math.ceil(q / catalogue[i].package_size - 1e-9))
        for i, q in sorted(needed.items())
        if not catalogue[i].pantry_staple
    ]


def price_of(item: Item, chain: str, prices: Prices) -> Optional[float]:
    each = prices.per_package.get(item.ingredient_id, {}).get(chain)
    return None if each is None else round(each * item.packages, 2)


def compare(items: List[Item], prices: Prices) -> Comparison:
    unknown = [i.ingredient_id for i in items
               if any(price_of(i, c, prices) is None for c in CHAINS)]
    totals = {
        c: round(sum(price_of(i, c, prices) for i in items if i.ingredient_id not in unknown), 2)
        for c in CHAINS
    }
    ranked = dict(sorted(totals.items(), key=lambda kv: kv[1]))
    return Comparison(ranked, unknown, round(sum(totals.values()) / len(CHAINS), 2))
