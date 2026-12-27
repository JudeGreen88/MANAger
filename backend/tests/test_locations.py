"""Neighbourhoods, branches and the nearest branch of each chain."""
import json
from types import SimpleNamespace as At

import pytest

from manager import locations, shopping
from manager.catalogue import CHAINS

HOODS = locations.neighbourhoods()
SAVED = json.loads(shopping.PRICES_PATH.read_text(encoding="utf-8"))


def test_places_are_in_the_jerusalem_area_and_named_in_both_languages():
    places = [*locations.branches(), *HOODS.values()]
    assert all(31.70 < p.lat < 31.87 and 35.12 < p.lon < 35.27 and p.name and p.name_he for p in places)
    assert len({(b.chain, b.store_id) for b in locations.branches()}) == len(locations.branches())
    assert len({h.name_he for h in HOODS.values()}) == len({h.name for h in HOODS.values()}) == len(HOODS)


def test_every_branch_has_prices_for_most_products():
    for b in locations.branches():
        assert len(SAVED[b.chain][b.store_id]["prices"]) >= 40, b.name


def test_distance_is_a_straight_line():
    # One degree of latitude is about 111.2 km; of longitude at 60 degrees, half of that.
    assert locations.distance_km(At(lat=31, lon=35), At(lat=32, lon=35)) == pytest.approx(111.2, abs=.1)
    assert locations.distance_km(At(lat=60, lon=35), At(lat=60, lon=36)) == pytest.approx(55.6, abs=.1)
    assert locations.distance_km(At(lat=31, lon=35), At(lat=31, lon=35)) == 0


@pytest.mark.parametrize("home, expected", [
    ("gilo", ("114", "001", "026")),
    ("givat_shaul", ("042", "013", "003")),
    ("kiryat_hayovel", ("005", "013", "003")),
    ("ramot", ("050", "003", "003")),
    ("german_colony", ("002", "002", "026")),
    ("talpiot", ("045", "002", "026")),
    (None, ("045", "001", "026")),
])
def test_nearest_branch_of_each_chain(home, expected):
    found = tuple(locations.nearest_branch(c, HOODS.get(home), SAVED[c]).store_id for c in CHAINS)
    assert found == expected


def test_no_branch_of_the_chain_is_nearer_than_the_one_used():
    for home in HOODS.values():
        prices = shopping.load_prices(home=home)
        for chain in CHAINS:
            nearest = min(locations.distance_km(home, b) for b in locations.branches() if b.chain == chain)
            assert prices.branches[chain].distance_km == round(nearest, 1)


def test_a_chain_without_any_prices_is_an_error_not_a_guess():
    with pytest.raises(ValueError, match="no branch"):
        locations.nearest_branch("osher_ad", HOODS["gilo"], [])
