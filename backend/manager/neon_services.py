"""Connections to the Neon services, configured from the env vars that
`neon deploy` / `neon env pull` write to .env.local (or .env).

Sign-in lives in manager/auth.py. The Neon Auth check here only confirms the
service is reachable. Realtime has no Python client; it is checked with the
Neon CLI in scripts/neon_smoke.py.

Every row and file written by the checks is test data and is removed again.
"""
from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import Callable, Dict, Mapping, NamedTuple, Optional

import boto3
import psycopg
import requests
from botocore.config import Config
from dotenv import load_dotenv

BACKEND = Path(__file__).resolve().parent.parent
ROOT = BACKEND.parent  # neon.ts, .neon and `neon env pull` live at the repo root
BUCKET = "uploads"  # declared in neon.ts
FUNCTION_SLUG = "hello"  # declared in neon.ts
TIMEOUT = 30  # seconds; a suspended database takes a moment to wake


def load_env() -> None:
    """Load the local env files. Variables already set are not overwritten."""
    load_dotenv(ROOT / ".env.local")
    load_dotenv(ROOT / ".env")


def require(name: str, env: Optional[Mapping[str, str]] = None) -> str:
    value = (os.environ if env is None else env).get(name, "")
    if not value:
        raise RuntimeError(f"{name} is not set. Run `neon env pull` in the project root.")
    return value


def connect(direct: bool = False) -> psycopg.Connection:
    """Postgres connection: pooled for app queries, direct for schema changes."""
    name = "DATABASE_URL_UNPOOLED" if direct else "DATABASE_URL"
    return psycopg.connect(require(name), connect_timeout=TIMEOUT)


def storage_client():
    """S3 client for Neon Object Storage (path-style addressing is required)."""
    return boto3.client(
        "s3",
        endpoint_url=require("AWS_ENDPOINT_URL_S3"),
        region_name=require("AWS_REGION"),
        aws_access_key_id=require("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=require("AWS_SECRET_ACCESS_KEY"),
        config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
    )


def function_url(slug: str, env: Optional[Mapping[str, str]] = None) -> str:
    branch = require("NEON_BRANCH_ID", env)
    suffix = require("NEON_FUNCTION_HOST_SUFFIX", env)
    return f"https://{branch}-{slug}{suffix}"


def check_postgres() -> str:
    """Write and read one row in a temporary table that is dropped on commit."""
    marker = f"test-data-{uuid.uuid4().hex}"
    with connect() as conn, conn.cursor() as cur:
        cur.execute("CREATE TEMP TABLE smoke_test_data (note text) ON COMMIT DROP")
        cur.execute("INSERT INTO smoke_test_data VALUES (%s)", (marker,))
        cur.execute("SELECT note FROM smoke_test_data")
        if cur.fetchone()[0] != marker:
            raise AssertionError("row read back does not match")
    return "Wrote a test-data row and read it back over the pooled connection."


def check_storage() -> str:
    """Upload, download, presign and delete one test-data file."""
    s3 = storage_client()
    key = f"test-data/smoke-{uuid.uuid4().hex}.txt"
    body = b"Test data"
    s3.put_object(Bucket=BUCKET, Key=key, Body=body, ContentType="text/plain")
    try:
        if s3.get_object(Bucket=BUCKET, Key=key)["Body"].read() != body:
            raise AssertionError("downloaded file does not match")
        signed = s3.generate_presigned_url(
            "get_object", Params={"Bucket": BUCKET, "Key": key}, ExpiresIn=60
        )
        if requests.get(signed, timeout=TIMEOUT).content != body:
            raise AssertionError("presigned URL did not return the file")
        unsigned = requests.get(signed.split("?")[0], timeout=TIMEOUT)
        if unsigned.ok:
            raise AssertionError("private bucket allowed an anonymous read")
    finally:
        s3.delete_object(Bucket=BUCKET, Key=key)
    if s3.list_objects_v2(Bucket=BUCKET, Prefix=key).get("KeyCount"):
        raise AssertionError("test file was not deleted")
    return (
        "Uploaded, downloaded and presigned a test-data file; anonymous read was "
        f"refused (HTTP {unsigned.status_code}); file deleted."
    )


def check_function() -> str:
    response = requests.get(function_url(FUNCTION_SLUG), timeout=TIMEOUT)
    response.raise_for_status()
    return f"HTTP {response.status_code}: {response.text.strip()[:80]}"


def check_auth() -> str:
    """Reachability only: no account is created and nobody signs in."""
    base = require("NEON_AUTH_BASE_URL")
    requests.get(f"{base}/ok", timeout=TIMEOUT).raise_for_status()
    jwks = requests.get(require("NEON_AUTH_JWKS_URL"), timeout=TIMEOUT)
    jwks.raise_for_status()
    keys = jwks.json().get("keys", [])
    if not keys:
        raise AssertionError("no signing keys published")
    return f"Service is up and publishes {len(keys)} signing key(s). Sign-in not tested."


CHECKS: Dict[str, Callable[[], str]] = {
    "Postgres": check_postgres,
    "Object Storage": check_storage,
    "Functions": check_function,
    "Neon Auth (reachability)": check_auth,
}


class Result(NamedTuple):
    service: str
    ok: bool
    detail: str


def run_checks():
    results = []
    for service, check in CHECKS.items():
        try:
            results.append(Result(service, True, check()))
        except Exception as error:  # report every service, even after a failure
            # Only the error type: messages can carry hosts or signed URLs.
            results.append(Result(service, False, type(error).__name__))
    return results
