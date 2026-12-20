"""Sign-up / sign-in round trip against Neon Auth, for you to run by hand:

    python -m scripts.neon_auth_check

It creates a real user in this branch's Neon Auth, so use a throwaway address
and a new password. The password is read from the keyboard and not stored.
The app's own sign-in screens are in app.py.
"""
from __future__ import annotations

import getpass
import sys

import jwt
import requests

from manager.neon_services import TIMEOUT, load_env, require

ORIGIN = "http://localhost:8501"  # localhost is a trusted origin by default


def main() -> int:
    load_env()
    base = require("NEON_AUTH_BASE_URL")
    email = input("Throwaway test email: ").strip()
    password = getpass.getpass("New password (8+ characters): ")
    session = requests.Session()
    session.headers["Origin"] = ORIGIN

    signup = session.post(
        f"{base}/sign-up/email",
        json={"name": "Test data user", "email": email, "password": password},
        timeout=TIMEOUT,
    )
    print(f"sign-up: HTTP {signup.status_code}")
    signin = session.post(
        f"{base}/sign-in/email",
        json={"email": email, "password": password},
        timeout=TIMEOUT,
    )
    print(f"sign-in: HTTP {signin.status_code}")
    if not signin.ok:
        print(signin.text[:200])
        return 1

    token = session.get(f"{base}/token", timeout=TIMEOUT)
    token.raise_for_status()
    value = token.json()["token"]
    key = jwt.PyJWKClient(require("NEON_AUTH_JWKS_URL")).get_signing_key_from_jwt(value)
    claims = jwt.decode(value, key.key, algorithms=["EdDSA"], options={"verify_aud": False})
    print(f"token signature verified, user id {claims['sub']}")

    signout = session.post(f"{base}/sign-out", json={}, timeout=TIMEOUT)
    print(f"sign-out: HTTP {signout.status_code}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
