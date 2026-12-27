"""Offline tests; live checks are in scripts/neon_smoke.py."""
import pytest

from manager import neon_services as neon


def test_function_url_is_built_from_branch_and_suffix():
    env = {"NEON_BRANCH_ID": "br-test", "NEON_FUNCTION_HOST_SUFFIX": ".compute.example.test"}
    assert neon.function_url("hello", env) == "https://br-test-hello.compute.example.test"


def test_missing_variable_names_it():
    with pytest.raises(RuntimeError, match="NEON_BRANCH_ID"):
        neon.function_url("hello", {})


def test_a_failing_check_is_reported_without_its_message(monkeypatch):
    def boom():
        raise ValueError("secret-test-data")

    monkeypatch.setattr(neon, "CHECKS", {"Broken": boom, "Fine": lambda: "ok"})
    assert neon.run_checks() == [
        neon.Result("Broken", False, "ValueError"),
        neon.Result("Fine", True, "ok"),
    ]
