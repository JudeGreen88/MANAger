"""Live end-to-end check of the Neon services. Run from the project root:

    python -m scripts.neon_smoke

Realtime is checked through the Neon CLI (there is no Python client), so `neon`
must be installed and signed in.
"""
from __future__ import annotations

import queue
import shutil
import subprocess
import sys
import threading
import time
import uuid

from manager.neon_services import ROOT, TIMEOUT, Result, connect, load_env, run_checks


def _wait_for(lines: "queue.Queue[str]", text: str, seconds: float) -> str:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            line = lines.get(timeout=0.5)
        except queue.Empty:
            continue
        if text in line:
            return line
    raise TimeoutError(f"Realtime did not send {text!r} within {seconds}s")


def check_realtime() -> str:
    """Subscribe to a throwaway table, insert a row, and wait for it to arrive."""
    neon = shutil.which("neon")
    if not neon:
        raise RuntimeError("the neon CLI is not on PATH")
    table = f"smoke_test_data_{uuid.uuid4().hex[:8]}"
    first, second = f"test-data-initial-{table}", f"test-data-live-{table}"
    with connect(direct=True) as conn:
        conn.autocommit = True
        conn.execute(f"CREATE TABLE {table} (id int PRIMARY KEY, note text)")
        process = None
        try:
            conn.execute(f"INSERT INTO {table} VALUES (1, %s)", (first,))
            process = subprocess.Popen(
                [neon, "realtime", "subscribe", f"SELECT id, note FROM {table}",
                 "--output", "json"],
                cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            )
            lines: "queue.Queue[str]" = queue.Queue()
            threading.Thread(
                target=lambda: [lines.put(line) for line in process.stdout], daemon=True
            ).start()
            _wait_for(lines, first, TIMEOUT * 2)
            started = time.monotonic()
            conn.execute(f"INSERT INTO {table} VALUES (2, %s)", (second,))
            _wait_for(lines, second, TIMEOUT)
            elapsed = time.monotonic() - started
        finally:
            if process:
                process.terminate()
                process.wait(timeout=TIMEOUT)
            conn.execute(f"DROP TABLE {table}")
    return (
        "Subscribed to a test-data table and received an inserted row "
        f"{elapsed:.2f}s later; table dropped."
    )


def main() -> int:
    load_env()
    results = run_checks()
    try:
        results.append(Result("Realtime", True, check_realtime()))
    except Exception as error:
        results.append(Result("Realtime", False, f"{type(error).__name__}: {error}"))
    for r in results:
        print(f"{'PASS' if r.ok else 'FAIL'}  {r.service}: {r.detail}")
    return 0 if all(r.ok for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
