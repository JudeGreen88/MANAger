# Neon services

Provisioned on 2026-12-13 on branch `production` of the team's Neon project. Sign-in uses
Neon Auth (`backend/manager/auth.py`, screens in `frontend/app.py`); users are in the `neon_auth` schema.

| Service | Declared in | Used from Python |
| --- | --- | --- |
| Postgres | project default | `backend/manager/neon_services.py` (`connect`) |
| Object Storage | `neon.ts`, private bucket `uploads` | `storage_client` |
| Functions | `neon.ts`, placeholder `hello.ts` | `function_url`; the function is public and unauthenticated |
| Neon Auth | `neon.ts` | `backend/manager/auth.py`, screens in `frontend/app.py` (see `docs/railway.md`) |
| Realtime | `neon.ts` | no Python client; checked with the Neon CLI |

## Data in Postgres

Four tables are copies of files in `backend/data/`. The files stay the source of truth and the app still
reads them. Refresh the copies after each change, including each price update, with
`python -m scripts.load_catalogue_to_neon` (from `backend/`):

| Table | File | Content |
| --- | --- | --- |
| `ingredients` | `catalogue.csv` | 56 rows, test data |
| `recipes` | `recipes.json` | 58 rows, test data |
| `products` | `product_map.csv` | the product of each chain for each ingredient |
| `branch_prices` | `branch_prices.json` | real shelf prices of 16 branches, with branch and file date |

Table `user_profiles` (`backend/manager/profile_store.py`) holds each user's questionnaire answers, including
health and kashrut choices, so limit who can access the project. Create it on a new branch with
`python -c "from manager.neon_services import load_env; from manager.profile_store import create_table; load_env(); create_table()"`.

## Setup on a new machine

1. Install Node, then `npm i -g neon@latest` and `npm install`.
2. `neon login`, then `neon link` and pick the team's project and branch.
3. `neon env pull`. It writes secrets to `.env.local` (git-ignored); never commit them.
4. `pip install -r requirements.txt` inside `.venv`.

## Checks

- Run these from `backend/`:
- `python -m scripts.neon_smoke`: live check of every service.
- `streamlit run neon_status.py`: the same checks without Realtime, in a browser. Local only.
- `python -m scripts.neon_auth_check`: optional sign-up and sign-in; creates a real user.

`neon deploy` changes the branch in use. Test changes on a development branch first
(`neon checkout dev --create`).

## Open for the team

- Is this the shared database for the roommates household (criterion H5)?
- Keep or remove Neon Auth, Realtime and the placeholder function; nothing in V1 core needs them.
- The project venv is Python 3.9, which newer releases of some libraries (boto3) no longer support.
