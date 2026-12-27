"""Refreshing the app's prices, offline with a stand-in library (test data)."""
import json
from datetime import date, datetime
from types import SimpleNamespace as NS

import pytest

from manager import shopping
from manager.catalogue import CHAINS
from manager.product_map import load_map
from scripts.fetch_branch_prices import BRANCHES
from scripts.update_branch_prices import update

TODAY = date(2026, 1, 20)
MAP = [p for p in load_map() if p.item_code]


def items(chain, price):
    """Every mapped product of the chain, exactly as the map describes it."""
    return [NS(item_code=p.item_code, name=p.name_in_file, price=price, quantity=p.package_size,
               unit_of_measure="", is_weighted=p.sold_by_weight, last_sale_time=None)
            for p in MAP if p.chain == chain]


def library(price=5, published=datetime(2026, 1, 20), change=None, broken=()):
    """`change(chain, items)` edits a file; chains in `broken` cannot be reached."""
    files = {}
    for b in BRANCHES:
        found = items(b.chain, price)
        files[b.chain.encode()] = NS(chain_id=b.chain, store_id=b.store_id,
                                     items=change(b.chain, found) if change else found)

    def adapter(slug):
        chain = slug.replace("-", "_")
        if chain in broken:
            raise ConnectionError("test data")
        name = f"Test-{chain}-{published:%Y%m%d}-{price}.gz"
        return NS(info=NS(chain_id=chain), download=lambda ref: chain.encode(),
                  latest=lambda file_type, store_id: NS(name=name, published_at=published))

    return NS(FileType=NS(PRICE_FULL="PriceFull"), get_adapter=adapter, parse=files.__getitem__)


@pytest.fixture
def run(tmp_path):
    path = tmp_path / "branch_prices.json"

    def go(**kwargs):
        return update(library(**kwargs), TODAY, path, tmp_path / "cache")

    go.path = path
    return go


def test_every_mapped_product_gets_the_price_of_its_own_branch(run):
    assert run() == []
    prices = shopping.load_prices(run.path)
    assert {(i, c) for i, chains in prices.per_package.items() for c in chains} == {
        (p.ingredient_id, p.chain) for p in MAP}
    for b in BRANCHES:
        assert prices.branches[b.chain] == (b.name, TODAY, b.name_he)


def test_a_chain_that_fails_keeps_its_last_valid_prices_and_date(run):
    run(price=5, published=datetime(2026, 1, 15))
    assert run(price=9, broken=("rami_levy",)) == ["rami_levy"]
    prices = shopping.load_prices(run.path)
    assert prices.per_package["pasta"] == {"shufersal": 9, "rami_levy": 5, "osher_ad": 9}
    assert prices.branches["rami_levy"].file_date == date(2026, 1, 15)
    assert prices.branches["osher_ad"].file_date == TODAY


@pytest.mark.parametrize("bad", [
    dict(published=datetime(2026, 1, 12)),  # over 7 days old
    dict(published=datetime(2026, 1, 14)),  # valid, but older than what is saved
    dict(change=lambda chain, found: found[:10]),  # an incomplete file
])
def test_a_bad_file_never_replaces_good_prices(run, bad):
    run(price=5, published=datetime(2026, 1, 15))
    before = json.loads(run.path.read_text(encoding="utf-8"))
    assert run(price=9, **bad) == list(CHAINS)
    assert json.loads(run.path.read_text(encoding="utf-8")) == before


def test_a_product_that_is_gone_or_changed_gets_no_price(run):
    codes = {p.ingredient_id: p.item_code for p in MAP if p.chain == "shufersal"}

    def change(chain, found):
        if chain == "shufersal":
            found = [i for i in found if i.item_code != codes["pasta"]]
            next(i for i in found if i.item_code == codes["tomato"]).is_weighted = False
            next(i for i in found if i.item_code == codes["rice"]).quantity = 5000
        return found

    assert run(change=change) == []
    prices = shopping.load_prices(run.path).per_package
    for ingredient in ("pasta", "tomato", "rice"):
        assert set(prices[ingredient]) == {"rami_levy", "osher_ad"}
