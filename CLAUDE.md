# ManaGer (מנה + manager)

Source of truth for scope: `MANAger_Product_Specification.md`. If this file and the spec disagree, stop and ask the team.

## Product
Mobile-first web app for Jerusalem students (19-30, dorms/shared flats, tight budget). It builds a weekly meal plan from a short profile, produces one shopping list, and ranks Shufersal, Rami Levy and Osher Ad from cheapest to most expensive for that basket. The user shops in person at the nearest branch. No delivery, no ordering. Main promise: save money.

## Stack
Python, Streamlit (`frontend/`), FastAPI (`backend/`), Claude API, Neon Auth login, shared GitHub repo. UI language: English in V1 core (Hebrew RTL in V1.1).

## Scope
**V1 core** (build this semester):
- Neon Auth sign-in (email and password); saved profile (US1)
- Onboarding: body, training, taste, sensitivities, eating habits, budget (US2-US4)
- Location by GPS or address/neighbourhood (US5)
- Weekly plan for chosen meals (breakfast/lunch/dinner), simple recipes (<=30 min, <=8 ingredients), reusing base ingredients across recipes (US6)
- Calories and protein on the card, carbs and fat in details, daily/weekly summary vs. target (US7)
- Swap a single meal (US8)
- Chain ranking from each chain's nearest-branch price file, with distance (US9)
- One combined shopping list for the chosen chain, rounded up to package sizes, no pantry staples (oil, salt, sugar, spices), price per item and total (US10)
- Check-off list for use in the store (US11)
- Accessibility: WCAG 2.0 A and AA checklist (IS 5568 level AA) and an accessibility statement (US23); details in the spec, "Accessibility (V1 core)"

**V1.1** (only after all completion criteria pass): list download, meal history, "now" suggestion, private-label vs. brands, over-budget options (keep / cheaper brands / replace 1-2 dishes), Hebrew RTL, promotions/seasons/holidays, roommates household.

**Later / out of scope**: pantry items at home; other plan durations; other cities or chains; families/non-students; splitting a basket across chains; delivery or pick-up; medical advice.

## Non-negotiable rules
1. Test data is always labelled as test data.
2. The AI never invents prices or products. It only picks recipes from the human-validated ingredient catalogue (~150 items mapped to product codes per chain).
3. All totals, quantities, nutrition values, package rounding and filtering are calculated in code from the catalogue, never by the AI, and are tested.
4. Allergen (gluten, dairy, nuts, eggs, soy, meat, fish...), vegetarian/vegan and kashrut filtering is done in code before recipes reach the AI. Kashrut is a recipe-level rule: no meat with dairy, no non-kosher categories (pork, seafood). Product certification is not verified; the app tells the user to check the label.
5. Price each chain from the file of its nearest branch, never a chain-wide price. Show the file date. Files must be no older than 7 days; fall back to the last valid file with its date shown.
6. An item with no price in any of the three branch files is excluded from every chain's total and marked "price unknown", so the ranking compares identical baskets. Show how many items are excluded.
7. Budget ceiling = target budget + chosen flexibility (strict 0%, flexible up to 10%). If the plan cannot fit, say so clearly (V1 core).
8. Savings baseline = average of the three chains for the same basket.
9. Nutrition values are shown as estimates, from one official source (candidate: Israeli Ministry of Health database, to verify).
10. Nothing outside V1 core is built before all eight completion criteria pass.
11. Accessible by default: every screen follows the spec's accessibility checklist. Colour is never the only signal, every control has a text label, everything works by keyboard and with a screen reader, GPS is never the only way to set a location, and the accessibility statement claims only what was tested. The legal position (turnover exemption) is re-checked before any revenue, business registration or partnership.

## Completion criteria (definition of done)
1. Sign-up to priced shopping list in under 5 minutes.
2. Every ingredient in every generated recipe exists in the catalogue: 0 unmatched.
3. Totals, quantities and nutrition come from code; a test checks them.
4. Prices come from files no older than 7 days, and the date is shown.
5. The plan stays within the budget ceiling, or the app says it cannot.
6. No recipe contains an ingredient conflicting with a marked sensitivity or diet (including meat+dairy for kashrut); an automated test checks it.
7. Runs on demo day from a public URL in a phone browser.
8. Accessibility checklist passes: automated check with no serious or critical issue, manual keyboard, screen-reader and 200% text runs of the full flow, and the statement linked on every screen.

## Build order (PROPOSED; the spec mentions six phases but does not list them, team to confirm)
1. Ingredient catalogue and tags (allergens, meat/dairy/pareve, nutrition per 100 g, package sizes).
2. Price-file pipeline and chain ranking (test the open-source price-file library first).
   2a. Risk-first spike before step 3: price a 15-20 item sample basket from real branch files of the three chains; report coverage, file date and the spread between chains in `docs/price_spike.md`.
3. Profile and calculation engine (calorie/protein targets, budget ceiling, filters) with tests.
4. AI plan generation restricted to the catalogue, plus single-meal swap.
5. Streamlit UI: sign-in, questionnaire, location, plan, ranking, shopping list, check-off, accessibility statement. Test accessibility of the first screens early.
6. Hardening and deploy: criteria tests, accessibility check (`docs/accessibility_check.md`), public URL, phone check.
7. (V1.1, only after steps 1-6 and all eight criteria pass) Roommates household, see `docs/roommates_household.md`. Depends on step 3 (profile and filters) and step 5 (sign-in, UI), and on a chosen shared database.

## V1.1 completion criteria: roommates household
H1. A shared meal passes the strictest common filter: an automated test over allergen, vegetarian/vegan and kashrut combinations (extends criterion 6).
H2. The pooled shopping list buys no more packages than the sum of each member's separate list.
H3. Members' cost shares sum exactly to the basket total, including the unused part of a package.
H4. A household of one gives the same result as the single-user flow.
H5. The shared database is chosen and documented before building starts.
H6. Invite code expiry, owner approval, member removal and the consent text work and are tested.

## Decision log
| Topic | Decision |
|---|---|
| Stores | One chain per basket |
| Branches | Nearest branch of each chain, by GPS or address |
| Meals | User picks breakfast/lunch/dinner for one week |
| Language | English V1 core, Hebrew V1.1 |
| Over budget | V1 core: say it cannot fit; V1.1: three options |
| Rounding | Up to each chain's own package size, in code; food sold by weight is not rounded (2026-12-27) |
| Missing prices | Excluded everywhere, marked "price unknown" |
| Kashrut | Recipe-level rule |
| Savings baseline | Average of the three chains |
| Personal saving | Under the chain ranking, the weekly plan compares the cheapest basket with what the user said they spend today (US3, 2026-12-30). It says "you could save" only when the basket has all three meals and every price; otherwise it names what is left out and says the real saving will be smaller. The savings baseline of the success metric stays the average of the three chains |
| UI design | Stitch prototype in `design/` (reference only, mock data labelled "Test data"); app stays Streamlit |
| Name and logo | Written "ManaGer" (was "MANAger"), 2026-12-27; wordmark with a fork as the first m, green `#137C3B` or white, files in `design/logo/`. File, folder, repository, Railway and Stitch project names keep the old spelling |
| Roommates household | V1.1, design in `docs/roommates_household.md`. Meals `together`/`solo` with portion size; strictest common allergen/diet/kashrut filter in code; owner builds and locks the plan; only the household total ceiling binds; leftover package split by use; join by expiring invite code with owner approval and own accounts; V1 core "people" only multiplies quantities |
| Roommates household | V1.1, design in `docs/roommates_household.md`. Meals `together`/`solo` with portion size; strictest common allergen/diet/kashrut filter in code; owner builds and locks the plan; only the household total ceiling binds; leftover package split by use; join by expiring invite code with owner approval and own Auth0 accounts; V1 core "people" only multiplies quantities |
| Database | Neon (serverless Postgres) for saved profiles (US1): table `profiles` keyed by Auth0 `sub`, profile as JSONB; `DATABASE_URL` only in `.streamlit/secrets.toml` or env, never committed; setup in `docs/neon_setup.md` |
| Accessibility | V1 core: build to IS 5568 level AA (WCAG 2.0 A and AA checklist) with an accessibility statement and completion criterion 8, even though the turnover exemption (up to ILS 100,000) probably applies today |
| Accessibility statement | Published in Hebrew and English, linked on every screen (2026-12-27, replaces the hold). Contact: "The ManaGer team" and the shared mailbox, without names or a phone number; the specification asks for both, so it needs updating. It says only what was tested; criterion 8 stays open until the automated check, the screen-reader run and the full keyboard run pass (`docs/accessibility_check.md`) |
| App green | `#137C3B`, with `#0F5F2E` for the large welcome panel (2026-12-27, replaces `#116546` and `#103F31`); brighter, and still passes the 4.5:1 text contrast minimum. `#16A34A` was rejected: 3.30:1 with white |
| Neon | Services provisioned (`docs/neon.md`); choosing Neon as the shared database for app data is still to be confirmed |
| Sign-in | Neon Auth, email and password, replaces Auth0 (2026-12-20); users are stored in Neon. The product specification still says Auth0 and needs updating |
| Daily targets | Mifflin-St Jeor times a training-frequency factor, lose -15% / gain +10% (no deficit under BMI 18.5); protein 0.8-1.8 g/kg by goal and training (`backend/manager/targets.py`). Estimates; factors still to be verified |
| Railway and code layout | Railway project `MANAger`: environments `production` (branch `main`) and `dev` (branch `dev`), each with services `frontend` and `backend`, root directories `/frontend` and `/backend`; app code is developed in two separate folders, `frontend/` and `backend/` (decided 2026-12-20). Replaces the earlier "no separate backend" scope: `backend/` is a FastAPI service that does all calculation, sign-in checks and data access; `frontend/` is Streamlit and reaches it only over HTTP (`docs/railway.md`) |
| Price-file library | `israeli-prices` (MIT), 2026-12-27; `il-supermarket-scraper` rejected because its licence forbids commercial use. `backend/scripts/fetch_branch_prices.py` downloads one Talpiot branch per chain (`docs/price_spike.md`) |
| Real prices | Connected 2026-12-27: `backend/scripts/update_branch_prices.py` writes the mapped products' prices, branch and file date to `backend/data/branch_prices.json` (committed; the server only reads it). A failed chain keeps its last valid prices and date. Each user gets the nearest branches (see "Location and nearest branch"). Refresh is manual, at least weekly |
| Location and nearest branch | The user picks a neighbourhood or dorms from a list of 65 (`backend/data/neighbourhoods.csv`), 2026-12-27. No GPS and no typed address: a team decision that narrows US5, so the product specification needs updating. Only the neighbourhood is saved. Each chain is priced at its nearest branch among those that sell at least 80% of our mapped products (16 branches in `backend/data/branches.csv`), so the baskets stay comparable. Distance is a straight line from the centre of the neighbourhood, calculated in code (`backend/manager/locations.py`). Profiles saved before this question use the Talpiot branches, and the app says so |
| Data copies in Neon | `scripts/load_catalogue_to_neon.py` copies ingredients, recipes, products and branch prices to Neon (2026-12-27, `docs/neon.md`); the files in `backend/data/` stay the source of truth and the app reads those |
| Product map | Each ingredient is mapped to one product per chain in `backend/data/product_map.csv` (2026-12-27): same barcode where possible, otherwise the closest regular product, sold in the last 14 days; produce and meat map to each chain's own by-weight item. 50 of 53 are in all three branches. Matches approved by the team 2026-12-27 (`docs/product_map.md`); the app uses its package sizes. Branches that sell the same product under another code use `backend/data/product_alternatives.csv` (same package, approved by a person); fresh chicken breast at Shufersal Sheli approved 2026-12-27, the rest waits in `docs/product_map.md` |
| Recipes and kashrut answer | 69 recipes and 56 ingredients, still test data, from the team's list (`docs/recipe_candidates.md`), 2026-12-27. Recipes that mix meat and dairy may exist in the app but are shown only to users who answer "Kashrut is not a factor for me"; the question has no default, and a missing answer is treated as keeping kashrut. Fish and sesame added to the allergens users can mark. Eight recipes (#64-71) are vegan and gluten-free, because those users had too few for a second week. Recipes and nutrition stay labelled test data |
| Ingredient reuse | The plan prefers recipes whose ingredients are already being bought, and liked foods (`backend/manager/planner.py`); how often a recipe may come back is in "Varied weeks" |
| Varied weeks | A week uses few ingredients in different ways (2026-12-30, replaces "a recipe at most twice a week"): every meal is a different recipe, lunches and dinners are cooked from at most 3 proteins that take turns, and the base (pasta, rice, bread) changes from one day to the next, while there is another choice. The budget comes first: if that week is over the ceiling, code replaces one meal at a time by a cheaper one, counting shekels and still without repeats (`_cheaper_week` in `backend/api.py`, 2026-12-30); the search also gets past weeks where no single change saves money; only if that is not enough does it repeat meals, one more at a time, then try the rule of before (any recipe up to twice), and the app says so. A budget cannot be met only when none of these fits, and then the week stays varied, because repeats would not help. The meals of a new week are saved with the profile (`week`), so new recipes never change it; weeks saved before that leave out the recipes added since (`ADDED_SINCE` in `backend/api.py`: add new recipes there too) and stay as they are until the user saves the answers or asks for the next week. If saving the same answers builds another week, the check-off list starts empty. The public sample week is 7 different dinners from beef, chicken and eggs. Three kosher ground beef recipes were added (test data), with photos |
| Claude chooses the meals (US6) | Claude suggests the week and code is the backup (2026-12-27, `docs/claude_planner.md`). It gets only recipes that passed the code filters, with facts calculated in code, plus the meals, eating style and liked foods; no name, contact, area, body data, allergies or kashrut answer. Code checks every choice, fills the rest, and makes a week over the budget ceiling cheaper, keeping what it can of Claude's choices. Asked only when answers are saved; the choices are stored in the profile (`claude_week`). Model `claude-haiku-5-5`, because the specification asks for a small model. Without `ANTHROPIC_API_KEY`, or on any error, the code chooses |
| Production site | https://frontend-production-35b3997b.up.railway.app, deployed from `main` (2026-12-27). It shares the Neon database and the Claude key with `dev` (`docs/railway.md`). `dev` is merged into `main` only after an explicit approval |
| Swap a meal (US8) | The swap button of a meal suggests 3 recipes at a time that pass the same code filters, with the change in the cheapest basket (2026-12-27). Swaps are saved with the profile (`swaps`), can be undone, and are dropped when a questionnaire answer changes. An amount that changes on the shopping list has to be checked off again |
| Next week | "Plan next week" builds a new week from the same answers and avoids the recipes of the week before (2026-12-27). Only the recipe ids of one week back are saved (`last_week`), so this small part of meal history (US13, V1.1) is built now by a team decision, because without it a returning user got the same week again; the product specification needs updating. The budget comes before variety: if the new week is over the ceiling, code brings back as few of last week's recipes as needed, before it repeats a meal within the week; if no week fits, at most a third of the meals come from last week (2026-12-30; `backend/api.py`, `_choose_week`). The app asks before it replaces the week, which cannot be brought back |
| Reload keeps the list and the sign-in | Checked items are saved with the profile (`checked`, the packages to buy per chain) (2026-12-30). A swap unchecks only what has a new number of packages or kilograms; a new week or a changed answer clears them. The sign-in is kept up to 7 days in a cookie that page scripts cannot read, set by a route in `frontend/ui/stay_signed_in.py`; the frontend starts with `server.py` and needs Streamlit 1.69. This is not a memory of past purchases, which is still to be decided |
| Where to buy | The weekly plan opens with the chain ranking (branch, price-file date, total, budget) and a button to the shopping tab at its top and bottom, because users did not find the shopping tab (2026-12-27) |
| Johan's design, visuals only | From Johan's draft PR 13 the app takes the home page, the green cards, the read-only public sample week and the photo style, on `feature/design-and-shopping` (2026-12-27). Recipe discovery (likes and dislikes that change the plan) is left out: planner, profile, stored data, prices and sign-in are unchanged. The sample week uses the same dated branch prices as the app |
| Recipe photos | One photo per recipe in `frontend/static/recipes/<recipe id>.webp`, shown in the weekly plan; a test checks that none is missing. Photos added since 2026-12-27 were generated with AI in Google Stitch or Gemini to match Johan's, showing only the recipe's own ingredients. They are illustrations: allergens and kashrut are decided by code, never by a photo |
| Open: two profile stores | The Database row (`profiles`, Auth0 `sub`, `backend/manager/db.py`) predates the Neon Auth sign-in; the app uses `user_profiles` (`backend/manager/profile_store.py`). Team to keep one |

**Open**: cost per weekly plan (first real week $0.0023; average not measured, `python -m scripts.try_claude_planner 50`); whether Claude's weeks cost more than the code's (not measured); nutrition data source; accessibility items to verify (official regulation text, IS 5568 edition, statement language, Streamlit and sign-in screen limits).

## Team and conventions
Roles: price data; catalogue and AI prompt; interface and integration. Keep commits small, add a decision-log line whenever a decision changes. Test command: `python -m pytest -q` (activate `.venv` first).
