"""Shared presentation for the live Streamlit screens."""
from base64 import b64encode
from html import escape
from pathlib import Path

import streamlit as st

from ui.i18n import LANGUAGES, language, tr

STYLES = Path(__file__).with_name("theme.css").read_text(encoding="utf-8")
# Copies of design/logo/: only frontend/ is deployed (docs/railway.md).
ASSETS = Path(__file__).with_name("assets")
FAVICON = ASSETS / "favicon-32.png"
LOGO = "data:image/svg+xml;base64," + b64encode((ASSETS / "logo-green.svg").read_bytes()).decode()


def apply() -> None:
    lang = language()
    direction = "rtl" if lang == "he" else "ltr"
    st.html(
        f"<style>{STYLES}</style><script>"
        f'document.documentElement.lang = "{lang}";'
        f'document.documentElement.dir = "{direction}";'
        "</script>",
        unsafe_allow_javascript=True,
    )


def scroll_to_top() -> None:
    """After a long form or list, show the new screen from its start."""
    st.html(
        "<script>document.querySelector('[data-testid=\"stMain\"]')?.scrollTo(0, 0);</script>",
        unsafe_allow_javascript=True,
    )


def focus(key: str) -> None:
    """Put the keyboard back on a button after the one that was pressed is gone."""
    st.html(
        f"<script>setTimeout(() => document.querySelector('.st-key-{key} button')?.focus(), 100);</script>",
        unsafe_allow_javascript=True,
    )


def _set_language() -> None:
    st.query_params["lang"] = st.session_state.ui_language


def masthead() -> None:
    with st.container(key="masthead", horizontal=True, vertical_alignment="center"):
        st.html(
            f'<div class="mana-brand"><img src="{LOGO}" alt="ManaGer"></div>',
            width="stretch",
        )
        st.selectbox(
            tr("Language", "שפה"), list(LANGUAGES), index=list(LANGUAGES).index(language()),
            format_func=LANGUAGES.__getitem__, key="ui_language", on_change=_set_language,
            label_visibility="collapsed", width=130,
        )


def hero(kicker: str, heading: str, description: str) -> None:
    st.html(
        '<section class="mana-hero">'
        f'<p class="mana-kicker">{escape(kicker)}</p><h1>{escape(heading)}</h1>'
        f'<p class="mana-hero-description">{escape(description)}</p>'
        '<div class="mana-hero-art" aria-hidden="true"><span></span><span></span><span></span></div>'
        '</section>'
    )
