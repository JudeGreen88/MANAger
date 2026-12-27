"""The product each chain sells for an ingredient, with its package size.

data/product_map.csv is approved by a person (docs/product_map.md). It holds no
prices: those are in data/branch_prices.json. data/product_alternatives.csv, also
approved by a person, lists the same product under another code, for branches
that do not sell the mapped one.
"""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional

DATA = Path(__file__).resolve().parent.parent / "data"
MAP_PATH = DATA / "product_map.csv"
ALTERNATIVES_PATH = DATA / "product_alternatives.csv"


class Product(NamedTuple):
    ingredient_id: str
    chain: str
    item_code: str  # "" when the branch file has no suitable product
    name_in_file: str
    package_size: Optional[float]  # usable amount: drained weight for cans
    package_unit: str
    sold_by_weight: bool  # the price is for package_size (1 kg); any amount can be bought
    note: str


def load_map(path: Path = MAP_PATH) -> List[Product]:
    with open(path, newline="", encoding="utf-8") as f:
        return [
            Product(**{**row,
                       "package_size": float(row["package_size"]) if row["package_size"] else None,
                       "sold_by_weight": row["sold_by_weight"] == "true"})
            for row in csv.DictReader(f)
        ]


def load_alternatives(products: List[Product], path: Path = ALTERNATIVES_PATH) -> List[Product]:
    """Each has the package of the mapped product, so the shopping list stays the same."""
    mapped = {(p.ingredient_id, p.chain): p for p in products}
    with open(path, newline="", encoding="utf-8") as f:
        return [mapped[row["ingredient_id"], row["chain"]]._replace(
            item_code=row["item_code"], name_in_file=row["name_in_file"]) for row in csv.DictReader(f)]


def by_ingredient(products: List[Product]) -> Dict[str, Dict[str, Product]]:
    """{ingredient id: {chain: product}}"""
    found: Dict[str, Dict[str, Product]] = {}
    for product in products:
        found.setdefault(product.ingredient_id, {})[product.chain] = product
    return found
