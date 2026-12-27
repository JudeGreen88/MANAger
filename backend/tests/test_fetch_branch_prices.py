"""Price-file download, offline with a stand-in library (test data)."""
from datetime import date, datetime
from types import SimpleNamespace as NS

import pytest

from manager.locations import Branch
from scripts.fetch_branch_prices import fetch, newest_files

TODAY = date(2026, 12, 27)
BRANCH = Branch("osher_ad", "026", "Test data", "Test data", "Test data", 31.7, 35.2)
NAME = "PriceFull-test-data.gz"


def library(published=datetime(2026, 12, 27, 8), chain="1", store="26", prices=(5, None)):
    downloads = []

    def download(ref):
        downloads.append(ref.name)
        return b"test data"

    ref = NS(name=NAME, published_at=published, store_id="026")

    parsed = NS(chain_id=chain, store_id=store, items=[NS(price=p) for p in prices])
    adapter = NS(info=NS(chain_id="1"), download=download)
    return NS(FileType=NS(PRICE_FULL="PriceFull"), get_adapter=lambda slug: adapter,
              parse=lambda payload: parsed, downloads=downloads, ref=ref)


def test_the_newest_file_of_each_wanted_branch_is_found_in_one_listing():
    def ref(store, day):
        return NS(name=f"{store}-{day}", store_id=store, published_at=datetime(2026, 12, day))

    listings = []

    def iter_files(file_type):
        listings.append(file_type)
        return iter([ref("026", 26), ref("026", 27), ref("026", 25), ref("001", 27), ref("3", 24)])

    lib = NS(FileType=NS(PRICE_FULL="PriceFull"), get_adapter=lambda slug: NS(iter_files=iter_files))
    found = newest_files([BRANCH, BRANCH._replace(store_id="003")], lib)
    assert {key: r.name for key, r in found.items()} == {
        ("osher_ad", "026"): "026-27", ("osher_ad", "003"): "3-24"}
    assert listings == ["PriceFull"]


def test_a_branch_without_a_file_is_refused(tmp_path):
    with pytest.raises(ValueError, match="no price file"):
        fetch(BRANCH, library(), TODAY, None, tmp_path)


def test_saves_the_file_and_does_not_download_it_twice(tmp_path):
    lib = library()
    result = fetch(BRANCH, lib, TODAY, lib.ref, tmp_path)
    assert result == (tmp_path / "osher_ad" / NAME, TODAY, 2, 1)
    assert result.path.read_bytes() == b"test data"
    assert fetch(BRANCH, lib, TODAY, lib.ref, tmp_path) == result
    assert lib.downloads == [NAME]


def test_a_seven_day_old_file_is_still_valid(tmp_path):
    lib = library(datetime(2026, 12, 20))
    assert fetch(BRANCH, lib, TODAY, lib.ref, tmp_path).path.exists()


@pytest.mark.parametrize("bad, message", [
    (dict(published=datetime(2026, 12, 19)), "days old"),
    (dict(published=None), "no date"),
    (dict(store="1"), "store 1"),
    (dict(chain="2"), "chain 2"),
    (dict(prices=(None,)), "no prices"),
    (dict(prices=()), "no prices"),
])
def test_a_bad_file_is_refused_and_not_saved(tmp_path, bad, message):
    lib = library(**bad)
    with pytest.raises(ValueError, match=message):
        fetch(BRANCH, lib, TODAY, lib.ref, tmp_path)
    assert not list(tmp_path.rglob("*.gz*"))
