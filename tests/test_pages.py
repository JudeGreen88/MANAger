"""Chaque page s'affiche sans erreur (test de fumée avec le framework de test de Streamlit)."""

import importlib
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

RACINE = Path(__file__).resolve().parent.parent
PAGES = sorted(p.name for p in (RACINE / "pages").glob("*.py"))


@pytest.fixture
def utilisateur(tmp_path, monkeypatch):
    monkeypatch.setenv("PANIER_DB", str(tmp_path / "t.db"))
    from core import db

    importlib.reload(db)
    return {"id": db.utilisateur("test@example.com"), "email": "test@example.com"}


def ouvrir(page: str, utilisateur: dict) -> AppTest:
    """Lance l'application complète (mode démo) puis ouvre la page : la navigation existe."""
    at = AppTest.from_file(str(RACINE / "app.py"), default_timeout=30)
    at.session_state["email_demo"] = utilisateur["email"]
    at.run()
    at.switch_page(f"pages/{page}").run()
    return at


@pytest.mark.parametrize("page", PAGES)
def test_page_sans_menu_ni_profil(page, utilisateur):
    at = ouvrir(page, utilisateur)
    assert not at.exception, [e.value for e in at.exception]


@pytest.mark.parametrize("page", PAGES)
def test_page_avec_menu(page, utilisateur):
    from core import db, donnees
    from services import menu

    prefs = dict(db.PREFS_DEFAUT, budget=400.0)
    db.ecrire_preferences(utilisateur["id"], prefs)
    plats, _ = menu.generer(
        {r["id"]: r for r in donnees.recettes_base()}, prefs, donnees.catalogue(), donnees.prix()["chaines"], graine=1
    )
    db.ecrire_menu(utilisateur["id"], db.debut_semaine(), plats)
    at = ouvrir(page, utilisateur)
    assert not at.exception, [e.value for e in at.exception]
