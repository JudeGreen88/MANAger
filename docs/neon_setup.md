# Neon database setup

MANAger stores saved profiles (US1) in Neon, a serverless Postgres.
Neon project: `MANA-GER` (region AWS Europe Central 1, Frankfurt), database `neondb`, branch `production`.

## 1. Get the connection string
Neon console → project MANA-GER → green **Connect** button → copy the
**pooled** connection string (starts with `postgresql://`, ends with `sslmode=require`).

## 2. Put it on your computer (never in GitHub)
```bash
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# then paste the string as DATABASE_URL in .streamlit/secrets.toml
```
`.streamlit/secrets.toml` is in `.gitignore`. The repo is public: a committed
connection string gives anyone full access to the database. If it ever leaks,
reset the password in Neon (Roles → Reset password).

## 3. Install and test
```bash
source .venv/bin/activate
pip install -r requirements.txt
DATABASE_URL="postgresql://..." python -m pytest -q backend/tests/test_db.py
```
The round-trip test creates the `profiles` table if needed, writes one row
labelled as test data, reads it back and deletes it.

## 4. Use in the app
```python
from manager import db

with db.connect() as conn:
    db.init_schema(conn)
    profile = db.load_profile(conn, user_sub)   # None = first time -> onboarding
    db.save_profile(conn, user_sub, profile_dict)
```

## 5. Deploy (Streamlit Community Cloud)
App settings → **Secrets** → paste `DATABASE_URL = "postgresql://..."`.

## Table
`profiles(auth0_sub TEXT PRIMARY KEY, profile JSONB, is_test_data BOOLEAN, created_at, updated_at)`.
The profile is JSON so the onboarding questions can change without a migration.
