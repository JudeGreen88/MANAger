"""Saved profiles in Postgres, one row per signed-in user.

`user_id` must come from the server-side sign-in session, never from input.
The answers include health and religious information; do not log them.
"""
from __future__ import annotations

from typing import Optional

from psycopg.types.json import Jsonb

from manager.neon_services import connect
from manager.profile import Profile

SCHEMA = """
CREATE TABLE IF NOT EXISTS user_profiles (
    user_id    text PRIMARY KEY,
    answers    jsonb NOT NULL,
    updated_at timestamptz NOT NULL DEFAULT now()
)
"""


def create_table() -> None:
    with connect(direct=True) as conn:
        conn.execute(SCHEMA)


def load_profile(user_id: str) -> Optional[Profile]:
    with connect() as conn:
        row = conn.execute(
            "SELECT answers FROM user_profiles WHERE user_id = %s", (user_id,)
        ).fetchone()
    return Profile.from_dict(row[0]) if row else None


def save_profile(user_id: str, profile: Profile) -> None:
    if profile.errors():
        raise ValueError("refusing to save an incomplete profile")
    with connect() as conn:
        conn.execute(
            "INSERT INTO user_profiles (user_id, answers) VALUES (%s, %s) "
            "ON CONFLICT (user_id) DO UPDATE SET answers = EXCLUDED.answers, updated_at = now()",
            (user_id, Jsonb(profile.to_dict())),
        )


def delete_profile(user_id: str) -> None:
    with connect() as conn:
        conn.execute("DELETE FROM user_profiles WHERE user_id = %s", (user_id,))
