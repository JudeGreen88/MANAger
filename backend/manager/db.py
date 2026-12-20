"""Database access: Neon (serverless Postgres).

Stores the saved user profile (US1). The connection string is never in the
repo: it comes from the DATABASE_URL environment variable or from
`.streamlit/secrets.toml` (git-ignored), see `docs/neon_setup.md`.

Profiles are keyed by the Auth0 user id (`sub`) and stored as JSON, so the
onboarding questionnaire can change without a schema migration.
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict, Optional

SCHEMA = """
CREATE TABLE IF NOT EXISTS profiles (
    auth0_sub   TEXT PRIMARY KEY,
    profile     JSONB NOT NULL,
    is_test_data BOOLEAN NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
"""


class DatabaseConfigError(RuntimeError):
    pass


def get_database_url() -> str:
    """Return the Neon connection string from env or Streamlit secrets."""
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        try:
            import streamlit as st

            url = str(st.secrets.get("DATABASE_URL", "")).strip()
        except Exception:  # no secrets file, or Streamlit not running
            url = ""
    if not url:
        raise DatabaseConfigError(
            "DATABASE_URL is not set. Put it in .streamlit/secrets.toml "
            "or in the environment (see docs/neon_setup.md)."
        )
    if not url.startswith(("postgresql://", "postgres://")):
        raise DatabaseConfigError("DATABASE_URL must start with postgresql://")
    return url


def connect(url: Optional[str] = None):
    """Open a connection. Neon requires SSL, which its URL already includes."""
    import psycopg

    return psycopg.connect(url or get_database_url())


def init_schema(conn) -> None:
    with conn.cursor() as cur:
        cur.execute(SCHEMA)
    conn.commit()


def save_profile(conn, auth0_sub: str, profile: Dict[str, Any], is_test_data: bool = False) -> None:
    """Insert or update the profile for this user."""
    if not auth0_sub:
        raise ValueError("auth0_sub is required")
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO profiles (auth0_sub, profile, is_test_data)
            VALUES (%s, %s::jsonb, %s)
            ON CONFLICT (auth0_sub) DO UPDATE
              SET profile = EXCLUDED.profile,
                  is_test_data = EXCLUDED.is_test_data,
                  updated_at = now()
            """,
            (auth0_sub, json.dumps(profile), is_test_data),
        )
    conn.commit()


def load_profile(conn, auth0_sub: str) -> Optional[Dict[str, Any]]:
    """Return the saved profile, or None for a first-time user."""
    with conn.cursor() as cur:
        cur.execute("SELECT profile FROM profiles WHERE auth0_sub = %s", (auth0_sub,))
        row = cur.fetchone()
    if row is None:
        return None
    value = row[0]
    return value if isinstance(value, dict) else json.loads(value)
