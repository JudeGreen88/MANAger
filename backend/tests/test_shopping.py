"""Portions, shopping list and chain ranking (test data)."""
from datetime import date

import pytest

from manager import shopping
from manager.catalogue import CHAINS, load_catalogue
from manager.portions import portion
from manager.recipes import load_recipes, nutrition

CAT = load_catalogue()
RECIPES = {r.id: r for r in load_recipes(CAT)}
PRICES = shopping.Prices(
    {"pasta": {"shufersal": 7, "rami_levy": 5, "osher_ad": 6},
     "tahini": {"shufersal": 18, "rami_levy": 16}},
    date(2026, 1, 1), True,
)


@pytest.mark.parametrize("meal,share", [("breakfast", 0.25), ("lunch", 0.40), ("dinner", 0.35)])
def test_portion_is_close_to_the_meal_share(meal, share):
    quantities = portion(RECIPES["chickpea_scramble"], meal, 2000, CAT)
    assert nutrition(quantities, CAT).kcal == pytest.approx(2000 * share, rel=0.05)


def test_portion_is_limited_and_units_are_whole():
    recipe = RECIPES["eggs_toast"]
    huge = portion(recipe, "lunch", 20000, CAT)
    assert huge["eggs"] == 5 and huge["bread"] == 200 and huge["salt"] == 1


def test_list_sums_rounds_up_and_drops_staples():
    servings = [{"pasta": 300, "salt": 2}, {"pasta": 200, "olive_oil": 5}]
    assert shopping.shopping_list(servings, 1, CAT) == [shopping.Item("pasta", 500, 1)]
    assert shopping.shopping_list(servings, 2, CAT) == [shopping.Item("pasta", 1000, 2)]
    assert shopping.shopping_list([{"pasta": 505}], 1, CAT)[0].packages == 2


def test_unknown_price_is_left_out_of_every_chain():
    items = [shopping.Item("pasta", 500, 2), shopping.Item("tahini", 30, 1)]
    result = shopping.compare(items, PRICES)
    assert result.unknown == ["tahini"]
    assert list(result.totals.items()) == [("rami_levy", 10), ("osher_ad", 12), ("shufersal", 14)]
    assert (result.baseline, result.saving) == (12, 2)


def test_old_prices_are_flagged():
    assert not shopping.is_stale(PRICES, date(2026, 1, 8))
    assert shopping.is_stale(PRICES, date(2026, 1, 9))


def test_test_prices_are_labelled_and_use_catalogue_ids():
    prices = shopping.load_prices()
    assert prices.is_test_data
    assert set(prices.per_package) <= set(CAT)
    assert all(set(p) <= set(CHAINS) for p in prices.per_package.values())
