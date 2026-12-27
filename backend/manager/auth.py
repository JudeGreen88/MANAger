"""Email and password sign-in with Neon Auth (users are stored in `neon_auth`).

One AuthClient per browser session: its cookie jar holds that user's session.
Passwords are sent to Neon Auth over HTTPS and are never stored or logged here.
"""
from __future__ import annotations

import os
from typing import NamedTuple, Optional

import requests

from manager.neon_services import TIMEOUT, require

MIN_PASSWORD = 8
DEFAULT_ORIGIN = "http://localhost:8501"  # set AUTH_ORIGIN for a deployed app


class AuthError(Exception):
    """A message that is safe to show to the user."""


class AuthConfigurationError(AuthError):
    """The sign-in provider is not configured for this instance."""


class User(NamedTuple):
    id: str
    name: str
    email: str


class AuthClient:
    def __init__(self, base_url: Optional[str] = None, session=None):
        try:
            self.base_url = (base_url or require("NEON_AUTH_BASE_URL")).rstrip("/")
        except RuntimeError as error:
            raise AuthConfigurationError("Account sign-in is not configured on this instance.") from error
        self.session = session or requests.Session()
        self.session.headers["Origin"] = os.environ.get("AUTH_ORIGIN", DEFAULT_ORIGIN)

    def _call(self, method: str, path: str, body=None):
        try:
            response = self.session.request(
                method, self.base_url + path, json=body, timeout=TIMEOUT
            )
        except requests.RequestException as error:
            raise AuthError("Could not reach the sign-in service. Try again.") from error
        if response.status_code == 429:
            raise AuthError("Too many attempts. Wait a minute and try again.")
        if not response.ok:
            message = ""
            if response.status_code < 500:
                try:
                    message = response.json().get("message", "")
                except ValueError:
                    pass
            raise AuthError(message or "The sign-in service had a problem. Try again.")
        return response.json()

    def current_user(self) -> Optional[User]:
        data = self._call("GET", "/get-session")
        if not data or not data.get("user"):
            return None
        user = data["user"]
        return User(user["id"], user.get("name", ""), user["email"])

    def _signed_in_user(self) -> User:
        user = self.current_user()
        if user is None:
            raise AuthError("Sign-in did not complete. Try again.")
        return user

    def sign_up(self, name: str, email: str, password: str) -> User:
        name, email = name.strip(), email.strip()
        if not name or not email:
            raise AuthError("Enter your name and email.")
        if len(password) < MIN_PASSWORD:
            raise AuthError(f"The password needs at least {MIN_PASSWORD} characters.")
        self._call("POST", "/sign-up/email", {"name": name, "email": email, "password": password})
        return self._signed_in_user()

    def sign_in(self, email: str, password: str) -> User:
        email = email.strip()
        if not email or not password:
            raise AuthError("Enter your email and password.")
        self._call("POST", "/sign-in/email", {"email": email, "password": password})
        return self._signed_in_user()

    def sign_out(self) -> None:
        self._call("POST", "/sign-out", {})
        self.session.cookies.clear()
