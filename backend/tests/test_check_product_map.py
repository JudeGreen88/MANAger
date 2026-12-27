"""The ingredient-to-product map, offline with test data."""
from datetime import date, datetime
from types import SimpleNamespace

import pytest

from manager.catalogue import CHAINS, load_catalogue
from manager.product_map import Product, load_map
from scripts.check_product_map import problems, unusable

CAT = load_catalogue()
MAP = load_map()
TODAY = date(2026, 1, 20)


def item(**changes):  # test data
    base = dict(name="Test  data", price=5, quantity=1, unit_of_measure="קילוגרם",
                is_weighted=False, last_sale_time=datetime(2026, 1, 19))
    return SimpleNamespace(**{**base, **changes})


def product(**changes):
    base = dict(ingredient_id="x", chain="shufersal", item_code="1", name_in_file="Test data",
                package_size=1000.0, package_unit="g", sold_by_weight=False, note="")
    return Product(**{**base, **changes})


def test_every_ingredient_on_the_shopping_list_has_one_row_per_chain():
    expected = [(i.id, c) for i in CAT.values() if not i.pantry_staple for c in CHAINS]
    assert sorted((p.ingredient_id, p.chain) for p in MAP) == sorted(expected)


def test_map_agrees_with_the_catalogue():
    for p in MAP:
        assert CAT[p.ingredient_id].product_codes[p.chain] == p.item_code
        if p.item_code:
            assert p.item_code.isdigit() and p.name_in_file and p.package_size > 0
            assert p.package_unit == CAT[p.ingredient_id].package_unit
        else:
            assert p.note  # a gap is always explained


def test_a_product_is_never_used_for_two_ingredients():
    used = [(p.chain, p.item_code) for p in MAP if p.item_code]
    assert len(used) == len(set(used))


def test_good_product_and_known_gap_have_no_problem():
    assert problems(product(), {"1": item()}, TODAY) == []
    assert problems(product(item_code=""), {}, TODAY) == []


@pytest.mark.parametrize("changes,text", [
    ({"price": None}, "no price"),
    ({"name": "Other"}, "the name is now"),
    ({"is_weighted": True}, "by weight"),
    ({"quantity": 2}, "the file says 2000"),
    ({"last_sale_time": datetime(2026, 1, 5)}, "last sold 2026-01-05"),
])
def test_changes_in_the_file_are_reported(changes, text):
    assert any(text in p for p in problems(product(), {"1": item(**changes)}, TODAY))


def test_missing_code_is_reported_and_a_note_explains_another_size():
    assert problems(product(), {}, TODAY) == ["the code is not in the file"]
    assert problems(product(note="Drained"), {"1": item(quantity=2)}, TODAY) == []


def test_only_a_doubtful_price_is_unusable():
    assert unusable(product(), item(name="Other", last_sale_time=datetime(2025, 1, 1))) == []
    for changes in ({"price": 0}, {"price": -1}, {"is_weighted": True}, {"quantity": 2}):
        assert unusable(product(), item(**changes))
