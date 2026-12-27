"""Download today's full price file of every branch in data/branches.csv.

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
from typing import Dict, List, NamedTuple, Tuple

from manager.locations import Branch, branches
from manager.shopping import MAX_PRICE_AGE_DAYS

CACHE = Path(__file__).resolve().parent.parent / "data" / "prices_cache"


class Result(NamedTuple):
    path: Path
    file_date: date
    items: int
    priced: int


def newest_files(wanted: List[Branch], library) -> Dict[Tuple[str, str], object]:
    """(chain, store id) -> its newest full price file, reading each chain's list only once."""
    newest = {}
    for chain, slug in dict.fromkeys((b.chain, b.slug) for b in wanted):
        stores = {b.store_id for b in wanted if b.chain == chain}
        try:
            for ref in library.get_adapter(slug).iter_files(library.FileType.PRICE_FULL):
                key = (chain, str(ref.store_id).zfill(3))
                if key[1] in stores and ref.published_at and (
                        key not in newest or ref.published_at > newest[key].published_at):
                    newest[key] = ref
        except Exception as error:  # one chain failing must not stop the others
            print(f"FAIL {chain}: could not list its files: {type(error).__name__}: {error}")
    return newest


def fetch(branch: Branch, library, today: date, ref, cache: Path = CACHE) -> Result:
    """Save `ref`, the branch's newest full price file, once it has been checked."""
    if ref is None:
        raise ValueError("no price file was found")
    adapter = library.get_adapter(branch.slug)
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
    newest = newest_files(branches(), israeli_prices)
    for branch in branches():
        try:
            result = fetch(branch, israeli_prices, date.today(), newest.get((branch.chain, branch.store_id)))
        except Exception as error:  # one chain failing must not stop the others
            failed += 1
            print(f"FAIL {branch.name}: {type(error).__name__}: {error}")
        else:
            print(f"OK   {branch.name}: file date {result.file_date}, "
                  f"{result.items} items, {result.priced} with a price\n     {result.path}")
    if failed:
        raise SystemExit(f"{failed} of {len(branches())} branches failed.")


if __name__ == "__main__":
    main()
