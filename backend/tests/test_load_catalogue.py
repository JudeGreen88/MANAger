"""Offline test of the data file to database row conversion."""
from manager.catalogue import load_catalogue
from scripts.load_catalogue_to_neon import SCHEMAS, all_rows, to_row


def test_every_row_field_has_a_column():
    tables = all_rows()
    assert set(tables) == set(SCHEMAS)
    for table, rows in tables.items():
        assert rows
        for row in rows:
            assert set(row) == set(rows[0])
            assert all(f"\n    {name} " in SCHEMAS[table] for name in row)


def test_ingredient_rows_keep_their_labels():
    for ingredient in load_catalogue().values():
        row = to_row(ingredient)
        assert row["is_test_data"] is ingredient.is_test_data
        assert row["allergens"] == sorted(ingredient.allergens)
