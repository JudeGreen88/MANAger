"""The only way the frontend reaches data: HTTP calls to the backend."""
from __future__ import annotations

import os
from typing import Optional

import requests

DEFAULT_URL = "http://localhost:8000"  # set BACKEND_URL for a deployed app
TIMEOUT = 60  # seconds; a suspended database takes a moment to wake
PLANNING_TIMEOUT = 90  # the same, and Claude gets two attempts of 20 seconds
UNAVAILABLE = "The service is not available. Try again."


class ApiError(Exception):
    """A message that is safe to show to the user."""

    def __init__(self, message: str, errors: Optional[list] = None):
        super().__init__(message)
        self.errors = errors or []


class SessionExpired(ApiError):
    pass


def call(
    method: str, path: str, token: Optional[str] = None, body: Optional[dict] = None,
    *, timeout: float = TIMEOUT,
) -> dict:
    base = os.environ.get("BACKEND_URL", DEFAULT_URL).rstrip("/")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    try:
        response = requests.request(method, base + path, json=body, headers=headers, timeout=timeout)
        data = response.json()
    except (requests.RequestException, ValueError) as error:
        raise ApiError(UNAVAILABLE) from error
    if response.status_code < 400:
        return data
    detail = data.get("detail") if isinstance(data, dict) else None
    if response.status_code == 401:
        raise SessionExpired(detail or "Sign in again.")
    if isinstance(detail, dict):
        raise ApiError("Some answers need fixing.", detail.get("errors"))
    raise ApiError(detail if isinstance(detail, str) else UNAVAILABLE)
