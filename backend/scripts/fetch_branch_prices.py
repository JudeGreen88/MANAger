"""Download today's full price file of one Jerusalem branch per chain.

Needs Python 3.10+ and its own environment (run from backend/):

    python3.12 -m venv ../.venv-prices
    ../.venv-prices/bin/pip install -r requirements-prices.txt
    ../.venv-prices/bin/python -m scripts.fetch_branch_prices

Files are saved as published in data/prices_cache/<chain>/ (git-ignored).
The app does not read them: update_branch_prices.py takes the prices it needs.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import NamedTuple

from manager.shopping import MAX_PRICE_AGE_DAYS

CACHE = Path(__file__).resolve().parent.parent / "data" / "prices_cache"


class Branch(NamedTuple):
    chain: str  # our key, as in manager.catalogue.CHAINS
    slug: str  # the israeli-prices key
    store_id: str
    name: str
    name_he: str = ""


# All three are in Talpiot. Ids and addresses come from the chains' own store
# files: Shufersal's of 2026-12-27, the other two of 2026-11-01.
BRANCHES = (
    Branch("shufersal", "shufersal", "045", "Shufersal Deal Talpiot, Pierre Koenig 35",
           "שופרסל דיל תלפיות, פייר קניג 35"),
    Branch("rami_levy", "rami-levy", "001", "Rami Levy Talpiot, HaOman 15",
           "רמי לוי תלפיות, האומן 15"),
    Branch("osher_ad", "osher-ad", "026", "Osher Ad Talpiot, Pierre Koenig 26",
           "אושר עד תלפיות, פייר קניג 26"),
)


class Result(NamedTuple):
    path: Path
    file_date: date
    items: int
    priced: int


def fetch(branch: Branch, library, today: date, cache: Path = CACHE) -> Result:
    """Save the branch's newest full price file, once it has been checked."""
    adapter = library.get_adapter(branch.slug)
    ref = adapter.latest(library.FileType.PRICE_FULL, store_id=branch.store_id)
    if ref.published_at is None:
        raise ValueError(f"no date in the file name {ref.name}")
    file_date = ref.published_at.date()
    if (today - file_date).days > MAX_PRICE_AGE_DAYS:
        raise ValueError(f"the newest file is from {file_date}, over {MAX_PRICE_AGE_DAYS} days old")

    path = cache / branch.chain / Path(ref.name).name
    payload = path.read_bytes() if path.exists() else adapter.download(ref)
    prices = library.parse(payload)
    if prices.chain_id != adapter.info.chain_id or int(prices.store_id) != int(branch.store_id):
        raise ValueError(f"the file is for chain {prices.chain_id}, store {prices.store_id}")
    priced = sum(1 for item in prices.items if item.price)
    if not priced:
        raise ValueError("the file has no prices")

    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_name(path.name + ".part")
        partial.write_bytes(payload)
        partial.replace(path)  # never leaves a half-written price file
    return Result(path, file_date, len(prices.items), priced)


def main() -> None:
    try:
        import israeli_prices
    except ImportError:
        raise SystemExit("israeli-prices is not installed; see the top of this script.")

    failed = 0
    for branch in BRANCHES:
        try:
            result = fetch(branch, israeli_prices, date.today())
        except Exception as error:  # one chain failing must not stop the others
            failed += 1
            print(f"FAIL {branch.name}: {type(error).__name__}: {error}")
        else:
            print(f"OK   {branch.name}: file date {result.file_date}, "
                  f"{result.items} items, {result.priced} with a price\n     {result.path}")
    if failed:
        raise SystemExit(f"{failed} of {len(BRANCHES)} branches failed.")


if __name__ == "__main__":
    main()
