"""Copy data/catalogue.csv into the `ingredients` table in Neon.

    python -m scripts.load_catalogue_to_neon

The CSV stays the source of truth: each run validates it and replaces the
table's contents in one transaction. The app itself still reads the CSV.
"""
from __future__ import annotations

from dataclasses import fields
from typing import Dict

from manager.catalogue import CHAINS, Ingredient, load_catalogue
from manager.neon_services import connect, load_env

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


def to_row(ingredient: Ingredient) -> Dict[str, object]:
    row = {f.name: getattr(ingredient, f.name) for f in fields(ingredient)}
    codes = row.pop("product_codes")
    row.update({f"code_{chain}": codes[chain] for chain in CHAINS})
    row["allergens"] = sorted(ingredient.allergens)
    return row


def main() -> None:
    load_env()
    rows = [to_row(i) for i in load_catalogue().values()]
    columns = list(rows[0])
    insert = "INSERT INTO ingredients ({}) VALUES ({})".format(
        ", ".join(columns), ", ".join(f"%({c})s" for c in columns)
    )
    with connect(direct=True) as conn:  # one transaction, committed on exit
        conn.execute(SCHEMA)
        conn.execute("DELETE FROM ingredients")
        with conn.cursor() as cur:
            cur.executemany(insert, rows)

    with connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT {} FROM ingredients".format(", ".join(columns)))
        stored = {r[0]: dict(zip(columns, r)) for r in cur.fetchall()}
    if stored != {r["id"]: r for r in rows}:
        raise SystemExit("FAIL: the table does not match the CSV")
    test_rows = sum(r["is_test_data"] for r in rows)
    print(f"OK: {len(stored)} ingredients in Neon match the CSV ({test_rows} are test data).")


if __name__ == "__main__":
    main()
