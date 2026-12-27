"""The shopping-list line for each way a chain can sell an item (test data)."""
import pytest
from streamlit.testing.v1 import AppTest

from ui.shopping_ui import item_label

OFFER = dict(available=True, sold_by_weight=False, packages=2, package_size=12.0, price=29.0)


@pytest.mark.parametrize("offer,unit,text", [
    ({}, "unit", "Test food · 2 × 12 unit (need 20 unit) · ₪29.00"),
    ({"sold_by_weight": True, "packages": 0.02, "package_size": 1000.0, "price": 0.18}, "g",
     "Test food · about 20 g, sold by weight · ₪0.18"),
    ({"available": False, "packages": None, "package_size": None, "price": None}, "g",
     "Test food · need 20 g, no matching product at Osher Ad · price unknown"),
    ({"price": None}, "unit", "Test food · 2 × 12 unit (need 20 unit) · price unknown"),
])
def test_item_label(offer, unit, text):
    item = {"name": "Test food", "unit": unit, "needed": 20, "chains": {"osher_ad": {**OFFER, **offer}}}
    assert item_label(item, "osher_ad", "Osher Ad") == text


def show(chains):
    from ui.shopping_ui import shopping_screen
    offer = dict(available=True, sold_by_weight=False, packages=1, package_size=500.0, price=5.0)
    shopping_screen({
        "chains": chains, "unknown": [], "baseline": 5.0, "saving": 0.0,
        "budget_ceiling": 100, "over_budget": False,
        "items": [{"id": "x", "name": "Test food", "category": "fruit", "unit": "g", "needed": 20,
                   "chains": {c["id"]: offer for c in chains}}],
    })


def chain(name, file_date, stale):
    return dict(id=name, name=name, total=5.0, branch=f"{name} test branch",
                branch_he=f"סניף {name}", file_date=file_date, stale=stale,
                city_he="ירושלים", distance_km=1.25)


def ranking_html(app):
    return next(e.proto.body for e in app.get("html") if "mana-rank-list" in e.proto.body)


def test_each_chain_shows_its_branch_and_file_date():
    app = AppTest.from_function(show, args=([chain("A", "2026-01-20", False),
                                             chain("B", "2026-01-19", False)],)).run()
    ranking = ranking_html(app)
    assert "about 1.2 km in a straight line · A test branch. Price file: 20/01/2026" in ranking
    assert "B test branch. Price file: 19/01/2026" in ranking
    assert not app.warning and not app.exception


def test_only_the_chain_with_old_prices_is_named():
    app = AppTest.from_function(show, args=([chain("A", "2026-01-20", False),
                                             chain("B", "2026-01-02", True)],)).run()
    assert "more than 7 days old: B (02/01/2026)." in app.warning[0].value


def test_hebrew_names_the_branch_and_its_file_date():
    app = AppTest.from_function(show, args=([chain("A", "2026-01-20", False)],))
    app.query_params["lang"] = "he"
    app.run()
    assert "סניף A. קובץ מחירים: 20/01/2026" in ranking_html(app)
    assert not app.exception


def test_every_catalogue_category_has_an_aisle():
    from manager.catalogue import load_catalogue
    from ui.shopping_ui import AISLES, SAME_AISLE
    categories = {i.category for i in load_catalogue().values()}
    assert categories <= set(AISLES) | set(SAME_AISLE)


def test_a_ticked_item_stays_ticked_when_the_chain_changes():
    app = AppTest.from_function(show, args=([chain("A", "2026-01-20", False),
                                             chain("B", "2026-01-19", False)],)).run()
    app.checkbox[0].check().run()
    app.radio(key="chain").set_value("B").run()
    assert app.checkbox[0].value
