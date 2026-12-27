import os

import pytest

from manager import db


def test_missing_url_gives_clear_error(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(db.DatabaseConfigError):
        db.get_database_url()


def test_url_from_environment(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@host/neondb?sslmode=require")
    assert db.get_database_url().startswith("postgresql://")


def test_rejects_non_postgres_url(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "mysql://u:p@host/db")
    with pytest.raises(db.DatabaseConfigError):
        db.get_database_url()


@pytest.mark.skipif(not os.environ.get("DATABASE_URL"), reason="needs a real Neon DATABASE_URL")
def test_profile_round_trip():
    with db.connect() as conn:
        db.init_schema(conn)
        sub = "test|pytest-profile"
        profile = {"budget_ils": 250, "diet": "vegetarian", "test_data": True}
        db.save_profile(conn, sub, profile, is_test_data=True)
        assert db.load_profile(conn, sub) == profile
        with conn.cursor() as cur:
            cur.execute("DELETE FROM profiles WHERE auth0_sub = %s", (sub,))
        conn.commit()
