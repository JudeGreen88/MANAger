"""Portions, shopping list and chain ranking (test data, except the last test)."""
from datetime import date

import pytest

from manager import shopping
from manager.catalogue import CHAINS, load_catalogue
from manager.locations import neighbourhoods
from manager.portions import portion
from manager.product_map import Product, by_ingredient, load_map
from manager.recipes import load_recipes, nutrition

CAT = load_catalogue()
RECIPES = {r.id: r for r in load_recipes(CAT)}
DAY = date(2026, 1, 1)
BRANCHES = {c: shopping.Branch("Test data", DAY) for c in CHAINS}
PRICES = shopping.Prices(
    {"pasta": {"shufersal": 7, "rami_levy": 5, "osher_ad": 6},
     "tahini": {"shufersal": 18, "rami_levy": 16}},
    BRANCHES,
)


@pytest.mark.parametrize("meal,share", [("breakfast", 0.25), ("lunch", 0.40), ("dinner", 0.35)])
def test_portion_is_close_to_the_meal_share(meal, share):
    quantities = portion(RECIPES["chickpea_scramble"], meal, 2000, CAT)
    assert nutrition(quantities, CAT).kcal == pytest.approx(2000 * share, rel=0.05)


def test_portion_is_limited_and_units_are_whole():
    recipe = RECIPES["eggs_toast"]
    huge = portion(recipe, "lunch", 20000, CAT)
    assert huge["eggs"] == 5 and huge["bread"] == 200 and huge["salt"] == 1


def each(count):
    return {c: count for c in CHAINS}


def product(ingredient, chain, size, by_weight=False, code="1"):  # test data
    return Product(ingredient, chain, code, "Test data", size, "g", by_weight, "")


def products(ingredient, sizes, by_weight=False):
    return {ingredient: {c: product(ingredient, c, s, by_weight, "1" if s else "")
                         for c, s in zip(CHAINS, sizes)}}


def test_list_sums_rounds_up_and_drops_staples():
    pasta = products("pasta", (500, 500, 500))
    servings = [{"pasta": 300, "salt": 2}, {"pasta": 200, "olive_oil": 5}]
    assert shopping.shopping_list(servings, 1, CAT, pasta) == [shopping.Item("pasta", 500, each(1))]
    assert shopping.shopping_list(servings, 2, CAT, pasta) == [shopping.Item("pasta", 1000, each(2))]
    assert shopping.shopping_list([{"pasta": 505}], 1, CAT, pasta)[0].packages == each(2)


def test_each_chain_rounds_to_its_own_package():
    item, = shopping.shopping_list([{"eggs": 13}], 1, CAT, products("eggs", (12, 12, 18)))
    assert item.packages == {"shufersal": 2, "rami_levy": 2, "osher_ad": 1}
    prices = shopping.Prices({"eggs": {"shufersal": 14, "rami_levy": 15, "osher_ad": 21}},
                             BRANCHES)
    assert shopping.compare([item], prices).totals == {
        "osher_ad": 21, "shufersal": 28, "rami_levy": 30}


def test_food_sold_by_weight_is_not_rounded_up():
    item, = shopping.shopping_list([{"tomato": 850}], 1, CAT,
                                   products("tomato", (1000, 1000, 1000), by_weight=True))
    assert item.packages == each(0.85)
    prices = shopping.Prices({"tomato": each(8.9)}, BRANCHES)
    assert shopping.price_of(item, "shufersal", prices) == 7.57  # 0.85 kg x 8.90


def test_product_missing_in_one_chain_is_left_out_everywhere():
    item, = shopping.shopping_list([{"chia": 60}], 1, CAT, products("chia", (300, 230, None)))
    assert item.packages == {"shufersal": 1, "rami_levy": 1, "osher_ad": None}
    # Even a stray price does not bring it back.
    prices = shopping.Prices({"chia": each(10)}, BRANCHES)
    result = shopping.compare([item], prices)
    assert result.unknown == ["chia"] and set(result.totals.values()) == {0}


def test_unknown_price_is_left_out_of_every_chain():
    items = [shopping.Item("pasta", 500, each(2)), shopping.Item("tahini", 30, each(1))]
    result = shopping.compare(items, PRICES)
    assert result.unknown == ["tahini"]
    assert list(result.totals.items()) == [("rami_levy", 10), ("osher_ad", 12), ("shufersal", 14)]
    assert (result.baseline, result.saving) == (12, 2)


def test_every_plan_ingredient_can_be_bought_with_the_real_map():
    everything = [dict(r.ingredients) for r in RECIPES.values()]
    mapped = by_ingredient(load_map())
    for item in shopping.shopping_list(everything, 1, CAT, mapped):
        for chain, count in item.packages.items():
            offer = mapped[item.ingredient_id][chain]
            if count is None:
                assert not offer.item_code
            else:
                assert count * offer.package_size >= item.needed - 1e-6  # never too little
                assert offer.sold_by_weight or (count - 1) * offer.package_size < item.needed


def test_prices_older_than_seven_days_are_flagged():
    branch = BRANCHES["shufersal"]
    assert not branch.is_stale(date(2026, 1, 8))
    assert branch.is_stale(date(2026, 1, 9))


@pytest.mark.parametrize("home", [None, *neighbourhoods().values()], ids=lambda h: h.id if h else "no answer")
def test_app_prices_come_from_dated_branch_files_of_mapped_products(home):
    prices = shopping.load_prices(home=home)
    assert set(prices.branches) == set(CHAINS)
    assert all(b.name and b.name_he and b.file_date for b in prices.branches.values())
    mapped = {(p.ingredient_id, p.chain) for p in load_map() if p.item_code}
    priced = {(i, c) for i, chains in prices.per_package.items() for c in chains}
    assert priced and priced <= mapped
    assert all(v > 0 for chains in prices.per_package.values() for v in chains.values())
