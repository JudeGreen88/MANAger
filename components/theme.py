"""Thème : chargement du CSS unique et petits éléments partagés (en-tête, cartes, jauge)."""

import html
from functools import lru_cache

import streamlit as st

from core import config

NOUVEL_ONGLET = '<span class="sr-only"> (s\'ouvre dans un nouvel onglet)</span>'


@lru_cache
def _css() -> str:
    return (config.DOSSIER_STYLES / "app.css").read_text(encoding="utf-8")


def appliquer() -> None:
    """Injecte le CSS et déclare la langue de la page (lecteurs d'écran)."""
    st.html(f"<style>{_css()}</style>")
    # Langue de la page = français (Streamlit met « en » par défaut).
    st.html("<script>document.documentElement.lang = 'fr';</script>", unsafe_allow_javascript=True)


def deco(texte: str) -> str:
    """Emoji décoratif : caché aux lecteurs d'écran."""
    return f'<span aria-hidden="true">{texte}</span>'


def hebreu(texte: str) -> str:
    """Texte en hébreu, marqué comme tel (langue + sens de lecture)."""
    return f'<span lang="he" dir="rtl">{html.escape(texte)}</span>'


def entete(titre: str, sous_titre: str = "") -> None:
    st.markdown(
        f'<div class="entete"><h1>{titre}</h1>' + (f"<p>{sous_titre}</p>" if sous_titre else "") + "</div>",
        unsafe_allow_html=True,
    )


def carte(html_interne: str, classe: str = "") -> None:
    st.markdown(f'<div class="carte {classe}">{html_interne}</div>', unsafe_allow_html=True)


def jauge_budget(cout: float, budget: float, texte_cout: str, texte_reste: str) -> None:
    ratio = 0 if budget <= 0 else cout / budget
    classe = "ok" if ratio <= 0.85 else ("alerte" if ratio <= 1 else "depasse")
    reste = budget - cout
    phrase = (
        f'<span class="vert">Il reste {texte_reste}</span>'
        if reste >= 0
        else f'<span class="rouge">Dépassement de {texte_reste}</span>'
    )
    pct = min(ratio, 1) * 100
    carte(
        f'<div class="carte-titre">Coût du menu</div>'
        f'<div class="carte-valeur">{texte_cout}</div>'
        f'<div class="jauge" role="progressbar" aria-valuemin="0" aria-valuemax="100" '
        f'aria-valuenow="{pct:.0f}" aria-label="Part du budget utilisée">'
        f'<div class="{classe}" style="width:{pct:.0f}%"></div></div>'
        f'<div class="carte-sous">{phrase} sur votre budget</div>'
    )
