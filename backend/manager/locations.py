"""Neighbourhoods, branches and the distance between them (US5, US9).

data/branches.csv lists the Jerusalem branches whose price file covers at least 80%
of our products; data/neighbourhoods.csv holds the centre of each neighbourhood.
Distances are straight lines, calculated here. No position is ever sent anywhere.
"""
from __future__ import annotations

import csv
import math
from functools import lru_cache
from pathlib import Path
from typing import Dict, Iterable, NamedTuple, Optional, Tuple

DATA = Path(__file__).resolve().parent.parent / "data"
EARTH_RADIUS_KM = 6371


class Branch(NamedTuple):
    chain: str  # our key, as in manager.catalogue.CHAINS
    store_id: str
    name: str
    name_he: str
    city_he: str
    lat: float
    lon: float

    @property
    def slug(self) -> str:
        return self.chain.replace("_", "-")  # the israeli-prices key


class Neighbourhood(NamedTuple):
    id: str
    name: str
    name_he: str
    lat: float
    lon: float


def _rows(name: str) -> Iterable[dict]:
    with (DATA / name).open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            yield {**row, "lat": float(row["lat"]), "lon": float(row["lon"])}


@lru_cache(maxsize=None)
def branches() -> Tuple[Branch, ...]:
    """The first branch of each chain is the one used when no neighbourhood is known."""
    return tuple(Branch(**row) for row in _rows("branches.csv"))


@lru_cache(maxsize=None)
def neighbourhoods() -> Dict[str, Neighbourhood]:
    return {row["id"]: Neighbourhood(**row) for row in _rows("neighbourhoods.csv")}


def default_branch(chain: str) -> Branch:
    return next(b for b in branches() if b.chain == chain)


def distance_km(a, b) -> float:
    """Straight line between two places that have lat and lon."""
    lat_a, lat_b = math.radians(a.lat), math.radians(b.lat)
    half = (math.sin((lat_b - lat_a) / 2) ** 2
            + math.cos(lat_a) * math.cos(lat_b) * math.sin(math.radians(b.lon - a.lon) / 2) ** 2)
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(half))


def nearest_branch(chain: str, home: Optional[Neighbourhood], priced: Iterable[str]) -> Branch:
    """The chain's branch nearest to `home`, among the store ids that have prices."""
    stores = set(priced)
    found = [b for b in branches() if b.chain == chain and b.store_id in stores]
    if not found:
        raise ValueError(f"no branch of {chain} has prices")
    return found[0] if home is None else min(found, key=lambda b: distance_km(home, b))
