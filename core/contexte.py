"""Fonctions partagées par toutes les pages Streamlit."""

import streamlit as st

from services import formats, menu

from . import db, donnees


def utilisateur() -> dict:
    return st.session_state["utilisateur"]


def preferences() -> dict:
    return db.lire_preferences(utilisateur()["id"]) or dict(db.PREFS_DEFAUT)


def recettes() -> dict:
    """Recettes de base + recettes IA de l'utilisateur, par id."""
    tout = {r["id"]: r for r in donnees.recettes_base()}
    tout.update({r["id"]: r for r in db.recettes_ia(utilisateur()["id"])})
    return tout


def menu_courant() -> tuple[str, list[dict] | None]:
    """(semaine, plats) : le menu le plus récent de l'utilisateur."""
    dernier = db.dernier_menu(utilisateur()["id"])
    return dernier if dernier else (db.debut_semaine(), None)


def sauver_menu(semaine: str, plats: list[dict]) -> None:
    db.ecrire_menu(utilisateur()["id"], semaine, plats)


def bandeau_prix_fictifs() -> None:
    p = donnees.prix()
    if p["fictif"]:
        st.warning(
            "⚠️ **PRIX FICTIFS** — données d'essai inventées pour tester l'application. "
            "Ce ne sont pas les vrais prix des magasins.",
            icon=None,
        )
    else:
        st.caption(
            f"Prix publiés par les chaînes, mis à jour le {formats.date_longue(p['date'])}. "
            "Promotions réservées aux membres de club non appliquées."
        )


def shekels(x: float) -> str:
    """Prix au format français : « 138,04 ₪ » (voir services/formats.py)."""
    return formats.prix(x)


def lien_jour(i: int) -> str:
    return menu.JOURS[i]


def cout_portion_txt(recette: dict, catalogue: dict, prix_chaines: dict) -> str:
    """Coût d'UNE portion dans la chaîne la moins chère : « ≈ 6,18 ₪ »."""
    c = menu.cout_plat(recette, catalogue, prix_chaines, 1)
    return "?" if c is None else f"≈{formats.NBSP}{formats.prix(c)}"


def noter(recette_id: str | None, action: str) -> None:
    """Enregistre une interaction (like, retire, cuisine…) : elle alimente le profil de goûts."""
    if recette_id:
        db.enregistrer_interaction(utilisateur()["id"], recette_id, action)
