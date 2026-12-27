# Price-file spike (build-order step 2a)

Status: **files obtained for all 3 chains (2026-12-27); ingredients mapped to products and
real baskets priced in the app.** This file
holds the plan, the candidates, the runbook and the results.

## Goal
Show that real branch price files can price a 15-20 item sample basket from `backend/data/catalogue.csv`
for Shufersal, Rami Levy and Osher Ad, and measure how far apart the chains are.

## Candidates (from a web search; licences and maintenance NOT verified)
| Library | What it is | Notes |
|---|---|---|
| `il-supermarket-scraper` (PyPI; GitHub: erlichsefi/israeli-supermarket-scarpers) | Raw price-file downloader for chains on the gov.il roster; Docker option | Some chain sites are blocked from outside Israel; only the current snapshot is available; fork maintenance looks uneven |
| `israeli-prices` (PyPI; GitHub: rxradar/israeli-prices) | Typed client, one interface for most roster chains, GTIN helper for cross-chain comparison | Announced Aug 2026, so young; check licence and recent commits |
| `korenLazar/supermarket-scraping` | Promotions-focused scraper | Probably not what we need (promotions are V1.1) |

Check for each: licence, last commit, open issues, which chains and file types (price vs
price-full), and whether it needs to run from an Israeli IP.

## Findings so far (2026-11-22, attempt on the development Mac, Python 3.9.6)
- `israeli-prices`: `pip` found no distribution (no versions listed for Python 3.9); not tested.
- `il-supermarket-scraper` 1.1.2 installs, and has scrapers for `SHUFERSAL`, `RAMI_LEVY`,
  `OSHER_AD`. Its `pip show` license field says **CUSTOM**: read the repo licence before use.
  It pulls heavy dependencies (playwright, pymongo).
- It **does not run on Python 3.9**: it calls `anext`, which exists only in Python 3.10+. No
  files were downloaded. **Use Python 3.10 or newer** (3.11/3.12 recommended).
- API notes: `ScarpingTask(enabled_scrapers=["SHUFERSAL", ...], files_types=["STORE_FILE"],
  output_configuration={"output_mode": "disk", "base_storage_path": "<dir>"}, multiprocessing=1)`,
  then `.start(limit=N)` and `.join()`; run it from a script file with an
  `if __name__ == "__main__":` guard (macOS multiprocessing). Scraper names are strings.
- Next: fetch `STORE_FILE` per chain to find a Jerusalem branch id, then fetch that branch's
  `PRICE_FULL_FILE` with `file_name_regex`.

## Runbook (run in your own terminal, in Israel)
Use a separate virtualenv and a fresh empty directory. Downloaded price files are untrusted
data: do not run anything from inside that directory, and read them with `python -I`.

```bash
mkdir -p ~/price_spike/work && cd ~/price_spike
python3 -m venv venv && source venv/bin/activate
pip install israeli-prices        # or: pip install il-supermarket-scraper
pip show israeli-prices           # note Version and License
```

Then follow the chosen library's README to fetch the **latest price file of one Jerusalem
branch per chain** (store ids differ per chain). Save the files under `~/price_spike/work`.
Never commit raw files; `data/prices_cache/` is git-ignored.

## What to measure
1. For 15-20 catalogue items, match by `name_he`/`name_en` (and barcode where possible):
   how many are found per chain?
2. File date of each branch file (completion criterion 4: no older than 7 days).
3. Parse problems: encoding, missing prices, units (per kg vs per package).
4. Basket total per chain for the matched items, and the spread vs the average of the three
   chains (tests the "saving" assumption; rule 8).
5. Items missing in any chain (these would be "price unknown" everywhere; rule 6).

## Decision after the spike
| Result | Next step |
|---|---|
| >= 90% of sample items priced in all 3 chains | Go: build step 2 pipeline on this library |
| 60-90% | Widen manual mapping or shrink the catalogue to the items that match |
| < 60%, or a chain is unavailable | Reconsider the library, or the 3-chain promise |

## Results (run 2026-11-22, Python 3.12, il-supermarket-scraper 1.1.2)
This is a partial run: **2 of 3 chains**, name matching only, no real basket yet.

- **Library:** `il-supermarket-scraper` 1.1.2 works on Python 3.12 (Homebrew `python@3.12`).
  `israeli-prices` 0.2.0 (MIT) also installs on 3.12; not used yet. The scraper's licence field
  is "CUSTOM": read it before depending on it.
- **Download works from this machine:** the Rami Levy file came via FTP
  (`url.retail.publishedprices.co.il`), Shufersal via its portal (`prices.shufersal.co.il`).
- **Branch lists (store files):** all 3 chains have Jerusalem branches (city code 3000):
  Shufersal 23, Rami Levy 11, Osher Ad 3. Store files are dated 2026-11-20 to 22.
- **Price files obtained:**
  | Chain | Branch | Items | Newest price update |
  |---|---|---|---|
  | Shufersal | store 002, "Shufersal Sheli Agron", Jerusalem | 8,094 | 2026-11-20 |
  | Rami Levy | store 001, Talpiot, Jerusalem | 12,958 | 2026-11-21 |
  | Osher Ad | **not obtained** (the file fetched was store 001, not a Jerusalem branch) | - | - |
  Files generated 2026-11-22, so within the 7-day limit (criterion 4).
- **Spread:** over 3,808 barcodes present in both files, Rami Levy Talpiot is on average about
  **9% cheaper** than Shufersal Sheli Agron (median ratio 0.909). This is a different branch
  format per chain (Sheli is a small-format Shufersal), so it is only a first signal, not a basket.
- **Catalogue matching (18 items, by Hebrew name keyword):** every item except bread matched at
  least one product in both files, but **keyword matching is too noisy to use**: "eggs" matched
  egg noodles, "onion" matched onion soup, "salt" matched seasoned sunflower seeds, "tomato" matched
  sauces. Bread found nothing; chicken breast found few. Only a human-validated barcode mapping
  (the ~150-item catalogue) will work, as the spec says.
- **Same-barcode overlap between the two chains:** about 10-30 barcodes for staples such as pasta,
  rice, tuna, chickpeas, tahini, cottage cheese and tofu. Fresh produce (tomato, cucumber, onion)
  and bread/chicken are mostly weighted or bakery items without a shared barcode.

### Problems and risks found
1. **Produce, bread and meat** need a rule: weighted items (`bIsWeighted`, price per kg) and items
   without a shared barcode are not comparable by barcode. Decide: map them to a representative
   weighted item per chain, or exclude them ("price unknown", rule 6).
2. **Osher Ad Jerusalem file** was not retrieved: filtering by store id found nothing, and the
   library listing may be paginated. Needs another attempt (try stores 003, 026, 028 with a
   different filter, or `israeli-prices`).
3. **File names** differ per chain (`PriceFull<chain>-<store>-<subchain>-<date>`); store ids are
   zero-padded; sub-chain matters (Shufersal store 002 appears as `-002-013-`).
4. **Heavy dependencies** (playwright, pymongo) and a custom licence; check before adopting.
5. Files are large (5-11 MB each, 8k-13k items): cache per branch (spec: cache Jerusalem files).

### Recommendation
**Go, with conditions.** Real branch files are reachable, fresh and show a visible price spread
between chains. Next: (a) get an Osher Ad Jerusalem file, (b) build the barcode mapping by hand
for 15-20 staples, (c) price a real basket in all 3 chains, (d) decide the rule for produce,
bread and meat, (e) review the library licence or switch to `israeli-prices`.

## Results (run 2026-12-27, Python 3.12, israeli-prices 0.3.1)
All 3 chains, one branch each, all in Talpiot. Run again with
`backend/scripts/fetch_branch_prices.py` (setup is at the top of the script). The app
reads the prices taken from them by `backend/scripts/update_branch_prices.py`.

| Chain | Branch | File date | Items | Valid barcode, not weighted |
|---|---|---|---|---|
| Shufersal | 045, Deal Talpiot, Pierre Koenig 35 | 2026-12-27 | 8,224 | 7,334 |
| Rami Levy | 001, Talpiot, HaOman 15 | 2026-12-27 | 12,825 | 12,181 |
| Osher Ad | 026, Talpiot, Pierre Koenig 26 | 2026-12-27 | 6,369 | 5,664 |

- **Library:** `israeli-prices` (MIT) is used. `il-supermarket-scraper` forbids commercial use
  without written permission, which conflicts with the business model.
- **Overlap:** 1,502 barcodes are in all 3 files.
- **Spread over those barcodes:** the median Rami Levy and Osher Ad price is about 11% below
  Shufersal; between Rami Levy and Osher Ad the median ratio is 1.0. Shelf prices without
  promotions, and not a real basket, so not a savings claim.
- **Store lists can be missing:** on this day Rami Levy and Osher Ad published no `Stores` file,
  so the branch ids are fixed in the script. Their ids and addresses come from the store files of
  2026-11-01; Shufersal's from its store file of 2026-12-27.
- **Mapping:** 50 of the 53 ingredients that can be on a shopping list (94%) have a product in all 3
  files, above the 90% "Go" line. Details and open questions: `docs/product_map.md`. The team
  approved the matches on 2026-12-27.
- **Real basket:** the app now prices the weekly basket from these files. Example (one person, 3 meals a
  day, 13 priced items, 1 left out): Rami Levy 221.70, Osher Ad 240.03, Shufersal 264.29 ILS. Example
  profile, one day, shelf prices without promotions: not a savings claim.
- **Still open:** an automatic refresh and a download test from the Railway server.

## Branches in Jerusalem (2026-12-27)
Every branch we know of was measured: how many of our mapped products (53; Osher Ad 50) have a
usable price in its own file. Branches with at least 80% are in `backend/data/branches.csv`.

| Chain | Used (products with a price) | Left out |
|---|---|---|
| Shufersal | 045 (53), 282 (53), 114 (52), 260 (52), 002 (49), 005 (49), 042 (47), 050 in Mevaseret Zion (46), 245 (43) | 15 small branches: Express, Good Market, Yesh, Yesh Hesed, Shaarei Revaha and Be (0 to 38) |
| Rami Levy | 001 (53), 005 (53), 002 (52), 013 (52), 003 (47) | - |
| Osher Ad | 026 (50), 003 (47) | 028 Shamgar (36) |

- **Price depends on the branch type:** for the 40 products sold in all of them, one package of each
  costs 603.80 ILS in the Shufersal Sheli branches and 555.80 in Shufersal Deal (about 9% less).
- **The list may be incomplete:** Rami Levy and Osher Ad published no store list on this day, so their
  branches come from a partial list of 2026-11-01. An earlier run counted 11 Rami Levy branches in
  Jerusalem; six are therefore not covered yet.
- **Positions** come from OpenStreetMap (© OpenStreetMap contributors). Most are the building or the
  shop; 005 Rami Levy, 114 and 282 are the street or the shopping centre, so they can be off by a few
  hundred metres.
