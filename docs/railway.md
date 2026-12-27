# Running and deploying

## Locally
The screens need Python 3.12, as on Railway (Streamlit 1.66 or later does not run on Python 3.9). Once:
`python3.12 -m venv .venv312 && .venv312/bin/pip install -r requirements.txt`. With `.env.local` at the repo root,
two terminals:

```bash
cd backend && ../.venv312/bin/python -m uvicorn api:app --port 8000
```

```bash
cd frontend && ../.venv312/bin/python -m streamlit run app.py
```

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
The team has not decided whether `dev` and `production` use separate Neon branches.
