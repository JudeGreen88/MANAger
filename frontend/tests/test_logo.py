"""The deployed logo files must stay identical to the originals in design/logo/."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("name", ["logo-green.svg", "favicon-32.png"])
def test_deployed_logo_matches_design(name):
    deployed = ROOT / "frontend" / "ui" / "assets" / name
    assert deployed.read_bytes() == (ROOT / "design" / "logo" / name).read_bytes()
