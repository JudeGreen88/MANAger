"""Offline test of the CSV to database row conversion."""
from manager.catalogue import load_catalogue
from scripts.load_catalogue_to_neon import SCHEMA, to_row


def test_every_row_field_has_a_column():
    for ingredient in load_catalogue().values():
        row = to_row(ingredient)
        assert all(f"\n    {name} " in SCHEMA for name in row)
        assert row["is_test_data"] is ingredient.is_test_data
        assert row["allergens"] == sorted(ingredient.allergens)
