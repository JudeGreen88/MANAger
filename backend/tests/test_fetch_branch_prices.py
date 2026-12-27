"""Price-file download, offline with a stand-in library (test data)."""
from datetime import date, datetime
from types import SimpleNamespace as NS

import pytest

from manager.catalogue import CHAINS
from scripts.fetch_branch_prices import BRANCHES, Branch, fetch

TODAY = date(2026, 12, 27)
BRANCH = Branch("osher_ad", "osher-ad", "026", "Test data")
NAME = "PriceFull-test-data.gz"


def library(published=datetime(2026, 12, 27, 8), chain="1", store="26", prices=(5, None)):
    downloads = []

    def download(ref):
        downloads.append(ref.name)
        return b"test data"

    def latest(file_type, store_id):
        assert (file_type, store_id) == ("PriceFull", "026")
        return NS(name=NAME, published_at=published)

    parsed = NS(chain_id=chain, store_id=store, items=[NS(price=p) for p in prices])
    adapter = NS(info=NS(chain_id="1"), latest=latest, download=download)
    return NS(FileType=NS(PRICE_FULL="PriceFull"), get_adapter=lambda slug: adapter,
              parse=lambda payload: parsed, downloads=downloads)


def test_one_branch_per_chain():
    assert tuple(b.chain for b in BRANCHES) == CHAINS


def test_saves_the_file_and_does_not_download_it_twice(tmp_path):
    lib = library()
    result = fetch(BRANCH, lib, TODAY, tmp_path)
    assert result == (tmp_path / "osher_ad" / NAME, TODAY, 2, 1)
    assert result.path.read_bytes() == b"test data"
    assert fetch(BRANCH, lib, TODAY, tmp_path) == result
    assert lib.downloads == [NAME]


def test_a_seven_day_old_file_is_still_valid(tmp_path):
    assert fetch(BRANCH, library(datetime(2026, 12, 20)), TODAY, tmp_path).path.exists()


@pytest.mark.parametrize("bad, message", [
    (dict(published=datetime(2026, 12, 19)), "days old"),
    (dict(published=None), "no date"),
    (dict(store="1"), "store 1"),
    (dict(chain="2"), "chain 2"),
    (dict(prices=(None,)), "no prices"),
    (dict(prices=()), "no prices"),
])
def test_a_bad_file_is_refused_and_not_saved(tmp_path, bad, message):
    with pytest.raises(ValueError, match=message):
        fetch(BRANCH, library(**bad), TODAY, tmp_path)
    assert not list(tmp_path.rglob("*.gz*"))
