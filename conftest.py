"""Shared by the backend and frontend tests."""
import pytest


@pytest.fixture(autouse=True)
def no_paid_calls(monkeypatch):
    """A key on this machine must never be used, or billed, by a test."""
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
