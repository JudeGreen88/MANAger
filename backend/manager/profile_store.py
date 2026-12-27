"""Saved profiles in Postgres, one row per signed-in user.

`user_id` must come from the server-side sign-in session, never from input.
The answers include health and religious information; do not log them.
"""
from __future__ import annotations

from typing import Optional

from psycopg.types.json import Jsonb

from manager.neon_services import connect
from manager.profile import Profile, TasteVote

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


def save_profile(user_id: str, profile: Profile) -> Profile:
    if profile.errors():
        raise ValueError("refusing to save an incomplete profile")
    with connect() as conn:
        row = conn.execute(
            "INSERT INTO user_profiles (user_id, answers) VALUES (%s, %s) "
            "ON CONFLICT (user_id) DO UPDATE SET answers = EXCLUDED.answers || "
            "jsonb_build_object('recipe_votes', COALESCE(user_profiles.answers -> 'recipe_votes', '{}'::jsonb)), "
            "updated_at = now() RETURNING answers",
            (user_id, Jsonb(profile.to_dict())),
        ).fetchone()
    return Profile.from_dict(row[0])


def save_recipe_vote(user_id: str, recipe_id: str, vote: TasteVote) -> bool:
    """Update just one vote so concurrent votes and profile edits are preserved."""
    with connect() as conn:
        result = conn.execute(
            "UPDATE user_profiles SET answers = jsonb_set(answers, '{recipe_votes}', "
            "COALESCE(answers -> 'recipe_votes', '{}'::jsonb) || jsonb_build_object(%s::text, %s::text)), "
            "updated_at = now() WHERE user_id = %s",
            (recipe_id, vote, user_id),
        )
        return result.rowcount == 1


def delete_profile(user_id: str) -> None:
    with connect() as conn:
        conn.execute("DELETE FROM user_profiles WHERE user_id = %s", (user_id,))
