"""Refreshing the app's prices, offline with a stand-in library (test data)."""
import json
from datetime import date, datetime
from types import SimpleNamespace as NS

import pytest

from manager import shopping
from manager.catalogue import CHAINS
from manager.locations import branches, default_branch, neighbourhoods
from manager.product_map import load_alternatives, load_map
from scripts.update_branch_prices import update

TODAY = date(2026, 1, 20)
MAP = [p for p in load_map() if p.item_code]


def items(chain, price):
    """Every mapped product of the chain, exactly as the map describes it."""
    return [NS(item_code=p.item_code, name=p.name_in_file, price=price, quantity=p.package_size,
               unit_of_measure="", is_weighted=p.sold_by_weight, last_sale_time=None)
            for p in MAP if p.chain == chain]


def library(price=5, published=datetime(2026, 1, 20), change=None, broken=()):
    """`change(branch, items)` edits a file; chains in `broken` cannot be reached."""
    files = {}
    for b in branches():
        found = items(b.chain, price)
        files[f"{b.chain}-{b.store_id}".encode()] = NS(
            chain_id=b.chain, store_id=b.store_id, items=change(b, found) if change else found)

    def adapter(slug):
        chain = slug.replace("-", "_")
        if chain in broken:
            raise ConnectionError("test data")
        refs = [NS(name=f"Test-{chain}-{b.store_id}-{published:%Y%m%d}-{price}.gz", store_id=b.store_id,
                   published_at=published) for b in branches() if b.chain == chain]
        return NS(info=NS(chain_id=chain), download=lambda ref: f"{chain}-{ref.store_id}".encode(),
                  iter_files=lambda file_type: iter(refs))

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
    for chain in CHAINS:
        b = default_branch(chain)
        assert prices.branches[chain] == (b.name, TODAY, b.name_he, b.city_he, None)
    saved = json.loads(run.path.read_text(encoding="utf-8"))
    assert {(c, s) for c, stores in saved.items() for s in stores} == {(b.chain, b.store_id) for b in branches()}


def test_a_chain_that_fails_keeps_its_last_valid_prices_and_date(run):
    run(price=5, published=datetime(2026, 1, 15))
    assert run(price=9, broken=("rami_levy",)) == [b for b in branches() if b.chain == "rami_levy"]
    prices = shopping.load_prices(run.path)
    assert prices.per_package["pasta"] == {"shufersal": 9, "rami_levy": 5, "osher_ad": 9}
    assert prices.branches["rami_levy"].file_date == date(2026, 1, 15)
    assert prices.branches["osher_ad"].file_date == TODAY


@pytest.mark.parametrize("bad", [
    dict(published=datetime(2026, 1, 12)),  # over 7 days old
    dict(published=datetime(2026, 1, 14)),  # valid, but older than what is saved
    dict(change=lambda branch, found: found[:10]),  # an incomplete file
])
def test_a_bad_file_never_replaces_good_prices(run, bad):
    run(price=5, published=datetime(2026, 1, 15))
    before = json.loads(run.path.read_text(encoding="utf-8"))
    assert run(price=9, **bad) == list(branches())
    assert json.loads(run.path.read_text(encoding="utf-8")) == before


def test_a_product_that_is_gone_or_changed_gets_no_price(run):
    codes = {p.ingredient_id: p.item_code for p in MAP if p.chain == "shufersal"}

    def change(branch, found):
        if branch.chain == "shufersal":
            found = [i for i in found if i.item_code != codes["pasta"]]
            next(i for i in found if i.item_code == codes["tomato"]).is_weighted = False
            next(i for i in found if i.item_code == codes["rice"]).quantity = 5000
        return found

    assert run(change=change) == []
    prices = shopping.load_prices(run.path).per_package
    for ingredient in ("pasta", "tomato", "rice"):
        assert set(prices[ingredient]) == {"rami_levy", "osher_ad"}


def test_a_branch_with_too_few_products_is_skipped_for_the_next_nearest(run):
    home = neighbourhoods()["givat_mordechai"]  # Shufersal 282 is in the same neighbourhood
    failed = run(change=lambda b, found: found[:20] if b.store_id == "282" else found)
    assert [b.store_id for b in failed] == ["282"]
    branch = shopping.load_prices(run.path, home).branches["shufersal"]
    assert branch.name.startswith("Shufersal Sheli Nayot")


def test_an_approved_alternative_is_used_only_where_the_mapped_product_is_missing(run):
    other = load_alternatives(load_map())[0]
    mapped = next(p for p in load_map() if (p.ingredient_id, p.chain) == (other.ingredient_id, other.chain))

    def change(branch, found):
        if branch.chain != other.chain:
            return found
        extra = [NS(**{**vars(i), "item_code": other.item_code, "price": 8})
                 for i in found if i.item_code == mapped.item_code]
        kept = [i for i in found if branch.store_id != "002" or i.item_code != mapped.item_code]
        return kept + extra

    run(change=change)
    saved = json.loads(run.path.read_text(encoding="utf-8"))[other.chain]
    assert saved["002"]["prices"][other.ingredient_id] == 8
    assert saved["045"]["prices"][other.ingredient_id] != 8


def test_alternatives_are_other_codes_of_mapped_products():
    products = load_map()
    codes = {(p.chain, p.item_code) for p in products}
    for a in load_alternatives(products):
        assert a.item_code and a.name_in_file and (a.chain, a.item_code) not in codes
