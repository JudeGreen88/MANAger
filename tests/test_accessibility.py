from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

try:
    import tomllib
except ImportError:  # Python < 3.11
    import tomli as tomllib

from manager import accessibility as a11y
from manager.catalogue import load_catalogue
from manager.filters import Restrictions, describe_violation, recipe_violations

CAT = load_catalogue()  # test data (labelled is_test_data)
ROOT = Path(__file__).resolve().parent.parent


def test_contrast_ratio_reference_values():
    assert a11y.contrast_ratio("#000000", "#FFFFFF") == pytest.approx(21.0)
    assert a11y.contrast_ratio("#FFFFFF", "#FFFFFF") == pytest.approx(1.0)
    # #767676 on white is the well-known grey just above 4.5:1.
    assert a11y.meets_aa("#767676", "#FFFFFF")
    assert not a11y.meets_aa("#777777", "#FFFFFF")


def test_contrast_rejects_bad_colour():
    with pytest.raises(ValueError):
        a11y.contrast_ratio("#FFF", "#000000")


@pytest.mark.parametrize("foreground,background", a11y.TEXT_PAIRS)
def test_every_theme_text_pair_meets_aa(foreground, background):
    assert a11y.meets_aa(foreground, background)


def test_old_design_colours_fail_for_normal_text():
    for colour in ("#16A34A", "#D97706"):
        assert not a11y.meets_aa("#FFFFFF", colour)
        assert a11y.meets_aa("#FFFFFF", colour, large_text=True)


def test_streamlit_theme_matches_checked_colours():
    with open(ROOT / ".streamlit" / "config.toml", "rb") as f:
        theme = tomllib.load(f)["theme"]
    assert theme["primaryColor"] == a11y.PRIMARY
    assert theme["backgroundColor"] == a11y.WHITE
    assert theme["secondaryBackgroundColor"] == a11y.SURFACE_ALT
    assert theme["textColor"] == a11y.TEXT
    assert a11y.meets_aa(theme["primaryColor"], theme["secondaryBackgroundColor"], True)


def test_hebrew_is_marked_and_escaped():
    assert a11y.hebrew_html("פסטה") == '<span lang="he" dir="rtl">פסטה</span>'
    out = a11y.hebrew_html('<img src=x onerror="a">')
    assert "<img" not in out and "&lt;img" in out


COMPLETE = a11y.AccessibilityStatement(
    adjustments=("Test data adjustment",),
    how_to_use="Test data instructions",
    inaccessible=(a11y.InaccessiblePart("Test data part", "Test data alternative"),),
    contact_name="Test data name",
    contact_email="test@example.com",
    contact_phone="000-0000000",
    last_checked=date(2026, 1, 1),
)


def test_empty_statement_cannot_be_rendered():
    empty = a11y.AccessibilityStatement()
    assert set(empty.missing_fields()) == {
        "adjustments",
        "how_to_use",
        "contact_name",
        "contact_email",
        "contact_phone",
        "last_checked",
    }
    with pytest.raises(ValueError):
        a11y.render_statement(empty)


@pytest.mark.parametrize(
    "change",
    [
        {"adjustments": (" ",)},
        {"how_to_use": ""},
        {"contact_name": " "},
        {"contact_email": ""},
        {"contact_phone": ""},
        {"last_checked": None},
        {"inaccessible": (a11y.InaccessiblePart("Part", ""),)},
    ],
)
def test_each_missing_field_blocks_rendering(change):
    with pytest.raises(ValueError, match=next(iter(change))):
        a11y.render_statement(replace(COMPLETE, **change))


def test_complete_statement_shows_all_content():
    text = a11y.render_statement(COMPLETE)
    for part in (
        "Test data adjustment",
        "Test data instructions",
        "Test data part. Another way: Test data alternative",
        "Test data name",
        "test@example.com",
        "000-0000000",
        "2026-01-01",
    ):
        assert part in text
    assert "coordinator" not in text
    assert "coordinator" in a11y.render_statement(
        replace(COMPLETE, coordinator="Test data coordinator")
    )


def test_every_filter_violation_has_a_text_description():
    everything = Restrictions(
        allergens=frozenset({"gluten", "dairy", "nuts", "eggs", "soy"}),
        vegan=True,
        kosher=True,
    )
    codes = recipe_violations(list(CAT) + ["unicorn"], CAT, everything)
    assert codes
    for code in codes:
        assert describe_violation(code, CAT).endswith(".")


def test_violation_descriptions_name_the_problem():
    assert (
        describe_violation("milk:allergen:dairy", CAT)
        == f"{CAT['milk'].name_en} contains an allergen you marked: dairy."
    )
    assert "vegan diet" in describe_violation("diet:vegan", CAT)
    assert "non-kosher" in describe_violation("kashrut:non_kosher", CAT)
    assert "meat and dairy" in describe_violation("kashrut:meat_and_dairy", CAT)
    with pytest.raises(ValueError):
        describe_violation("colour:red", CAT)
