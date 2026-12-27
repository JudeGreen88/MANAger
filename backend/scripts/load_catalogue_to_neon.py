"""Copy the data files into Neon: ingredients, recipes, products and branch prices.

    python -m scripts.load_catalogue_to_neon

The files in data/ stay the source of truth: each run validates them and replaces
the contents of these four tables in one transaction. The app itself still reads
the files. User tables are never touched.
"""
from __future__ import annotations

import json
from dataclasses import fields
from typing import Dict, List

from psycopg.types.json import Jsonb

from manager.catalogue import CHAINS, Ingredient, load_catalogue
from manager.locations import branches
from manager.neon_services import connect, load_env
from manager.product_map import load_map
from manager.recipes import Recipe, load_recipes
from manager.shopping import PRICES_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS ingredients (
    id                text PRIMARY KEY,
    name_en           text NOT NULL,
    name_he           text NOT NULL,
    category          text NOT NULL,
    allergens         text[] NOT NULL,
    kashrut           text NOT NULL CHECK (kashrut IN ('meat', 'dairy', 'pareve')),
    non_kosher        boolean NOT NULL,
    is_meat_or_fish   boolean NOT NULL,
    is_animal_product boolean NOT NULL,
    kcal_100g         double precision NOT NULL,
    protein_100g      double precision NOT NULL,
    carbs_100g        double precision NOT NULL,
    fat_100g          double precision NOT NULL,
    package_size      double precision NOT NULL CHECK (package_size > 0),
    package_unit      text NOT NULL CHECK (package_unit IN ('g', 'ml', 'unit')),
    pantry_staple     boolean NOT NULL,
    code_shufersal    text NOT NULL,
    code_rami_levy    text NOT NULL,
    code_osher_ad     text NOT NULL,
    is_test_data      boolean NOT NULL
)
"""
SCHEMAS = {
    "ingredients": SCHEMA,
    "recipes": """
CREATE TABLE IF NOT EXISTS recipes (
    id           text PRIMARY KEY,
    name         text NOT NULL,
    meals        text[] NOT NULL,
    minutes      integer NOT NULL,
    ingredients  jsonb NOT NULL,
    steps        text NOT NULL,
    is_test_data boolean NOT NULL,
    name_he      text NOT NULL,
    steps_he     text NOT NULL
)
""",
    "products": """
CREATE TABLE IF NOT EXISTS products (
    ingredient_id  text NOT NULL,
    chain          text NOT NULL,
    item_code      text NOT NULL,
    name_in_file   text NOT NULL,
    package_size   double precision,
    package_unit   text NOT NULL,
    sold_by_weight boolean NOT NULL,
    note           text NOT NULL,
    PRIMARY KEY (ingredient_id, chain)
)
""",
    "branch_prices": """
CREATE TABLE IF NOT EXISTS branch_prices (
    ingredient_id text NOT NULL,
    chain         text NOT NULL,
    price         double precision NOT NULL CHECK (price > 0),
    branch        text NOT NULL,
    branch_he     text NOT NULL,
    store_id      text NOT NULL,
    file_date     date NOT NULL,
    file          text NOT NULL,
    PRIMARY KEY (chain, store_id, ingredient_id)
);
ALTER TABLE branch_prices DROP CONSTRAINT IF EXISTS branch_prices_pkey;
ALTER TABLE branch_prices ADD PRIMARY KEY (chain, store_id, ingredient_id)
""",  # tables made before 2026-12-27 held one branch per chain
}


def to_row(ingredient: Ingredient) -> Dict[str, object]:
    row = {f.name: getattr(ingredient, f.name) for f in fields(ingredient)}
    codes = row.pop("product_codes")
    row.update({f"code_{chain}": codes[chain] for chain in CHAINS})
    row["allergens"] = sorted(ingredient.allergens)
    return row


def recipe_row(recipe: Recipe) -> Dict[str, object]:
    row = {f.name: getattr(recipe, f.name) for f in fields(recipe)}
    row["meals"] = list(recipe.meals)
    return row


def price_rows() -> List[Dict[str, object]]:
    data = json.loads(PRICES_PATH.read_text(encoding="utf-8"))
    return [
        {"ingredient_id": ingredient_id, "chain": b.chain, "price": price, "branch": b.name,
         "branch_he": b.name_he, "store_id": b.store_id, "file_date": entry["file_date"],
         "file": entry["file"]}
        for b in branches() if (entry := data[b.chain].get(b.store_id))
        for ingredient_id, price in entry["prices"].items()
    ]


def all_rows() -> Dict[str, List[Dict[str, object]]]:
    """{table: rows}, every file checked by the same code the app uses."""
    catalogue = load_catalogue()
    return {
        "ingredients": [to_row(i) for i in catalogue.values()],
        "recipes": [recipe_row(r) for r in load_recipes(catalogue)],
        "products": [p._asdict() for p in load_map()],
        "branch_prices": price_rows(),
    }


def main() -> None:
    load_env()
    tables = all_rows()
    with connect(direct=True) as conn:  # one transaction, committed on exit
        for table, rows in tables.items():
            columns = list(rows[0])
            insert = "INSERT INTO {} ({}) VALUES ({})".format(
                table, ", ".join(columns), ", ".join(f"%({c})s" for c in columns)
            )
            conn.execute(SCHEMAS[table])
            conn.execute(f"DELETE FROM {table}")
            with conn.cursor() as cur:
                cur.executemany(insert, [
                    {c: Jsonb(v) if isinstance(v, dict) else v for c, v in row.items()} for row in rows
                ])

    with connect() as conn:
        for table, rows in tables.items():
            columns = list(rows[0])
            stored = [dict(zip(columns, r)) for r in conn.execute(
                "SELECT {} FROM {}".format(", ".join(columns), table)).fetchall()]
            for row in stored:
                if "file_date" in row:
                    row["file_date"] = row["file_date"].isoformat()
            if len(stored) != len(rows) or any(row not in rows for row in stored):
                raise SystemExit(f"FAIL: table {table} does not match the data files")
            test_rows = sum(bool(row.get("is_test_data")) for row in rows)
            print(f"OK: {table}: {len(stored)} rows match the data files"
                  + (f" ({test_rows} are test data)" if test_rows else ""))


if __name__ == "__main__":
    main()
