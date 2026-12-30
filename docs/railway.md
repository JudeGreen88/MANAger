# Running and deploying

## Locally
The screens need Python 3.12, as on Railway (Streamlit 1.69 or later does not run on Python 3.9). Once:
`python3.12 -m venv .venv312 && .venv312/bin/pip install -r requirements.txt`. With `.env.local` at the repo root,
two terminals:

```bash
cd backend && ../.venv312/bin/python -m uvicorn api:app --port 8000
```

```bash
cd frontend && ../.venv312/bin/python -m streamlit run server.py
```

Start `server.py`, not `app.py`: it adds the route that keeps users signed in after a reload.

Tests, from the repo root: `.venv312/bin/python -m pytest -q`.

## Railway
Project `MANAger`. `production` deploys `main`, `dev` deploys `dev`. Services `frontend` and `backend`
have root directories `/frontend` and `/backend`; each has a `Procfile` and `.python-version`.

Variables to set in each environment (values are never committed):

| Service | Variable | Value |
|---|---|---|
| backend | `DATABASE_URL` | pooled Neon connection string |
| backend | `NEON_AUTH_BASE_URL` | from `neon env pull` |
| backend | `AUTH_ORIGIN` | the frontend's public URL, also added to Neon Auth's trusted domains |
| backend | `PORT` | `8000` |
| backend | `ANTHROPIC_API_KEY` | optional: lets Claude choose the meals (`docs/claude_planner.md`) |
| frontend | `BACKEND_URL` | `http://${{backend.RAILWAY_PRIVATE_DOMAIN}}:8000` |

Give only the frontend a public domain. The backend stays on the private network.

## Production
Address: https://frontend-production-35b3997b.up.railway.app (set up on 2026-12-27; it works once `dev` is merged into
`main`). Decisions of 2026-12-27:

- `dev` and `production` share one Neon database, so accounts work on both sites. A mistake on `dev` can therefore
  damage the data of real users: try schema changes and scripts that write to the database on a new Neon branch first.
- Both use the same `ANTHROPIC_API_KEY`. If it expires or is deleted, the code chooses the meals on both sites.
- Each frontend address must be in Neon Auth's trusted domains (`neon neon-auth domain list`), or sign-in fails.

Before a presentation: prices must be at most 7 days old (`python -m scripts.update_branch_prices`, then merge), and
the Railway trial must still have credit.
