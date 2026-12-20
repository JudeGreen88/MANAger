"""Point d'entrée de l'application. Lancer avec :  streamlit run app.py"""

import streamlit as st

from components import theme
from core import auth, donnees
from core import contexte as cx

VERSION = "5"

st.set_page_config(page_title="Panier de la semaine", page_icon="🥙", layout="wide")
theme.appliquer()

MOSAIQUE = [
    ("🍳", "t-parve"),
    ("🥗", "t-halavi"),
    ("🍗", "t-bassari"),
    ("🧆", "t-parve"),
    ("🍝", "t-halavi"),
    ("🍲", "t-parve"),
    ("🥙", "t-bassari"),
    ("🍆", "t-halavi"),
]


def page_connexion():
    theme.etroite()
    st.markdown(
        '<div class="entete"><h1 class="marque">Panier <b>de la semaine</b></h1>'
        "<p>7 dîners pour votre budget d'étudiant, et le supermarché le moins cher de Jérusalem.</p></div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="mosaique" aria-hidden="true">'
        + "".join(f'<div class="{c}">{e}</div>' for e, c in MOSAIQUE)
        + "</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        """
<div class="etapes">
  <div class="etape"><b>1</b><span>Indiquez votre budget, votre colocation et vos préférences (cacherout, végé…)</span></div>
  <div class="etape"><b>2</b><span>Recevez 7 dîners simples, modifiables en un clic</span></div>
  <div class="etape"><b>3</b><span>Comparez Shufersal, Rami Levy et Osher Ad, puis partez avec votre liste</span></div>
</div>""",
        unsafe_allow_html=True,
    )

    if auth.auth_configuree():
        st.button(
            "Continuer avec Google ou e-mail",
            type="primary",
            icon=":material/login:",
            on_click=st.login,
            width="stretch",
        )
        st.caption(
            "Pas encore de compte ? Le même bouton permet d'en créer un. "
            "Connexion sécurisée par Auth0 : l'application ne voit jamais votre mot de passe."
        )
    else:
        with st.container(border=True):
            st.markdown("**Mode démo local** · aucune connexion Auth0 n'est configurée.")
            with st.form("demo", border=False):
                email = st.text_input("Votre e-mail", placeholder="prenom@exemple.com", label_visibility="collapsed")
                if st.form_submit_button("Entrer", type="primary", icon=":material/arrow_forward:", width="stretch"):
                    if "@" in email and "." in email.split("@")[-1]:
                        st.session_state["email_demo"] = email.strip().lower()
                        st.rerun()
                    else:
                        st.error("Cette adresse e-mail ne semble pas valide.")
            st.caption("Sans mot de passe : uniquement pour tester sur votre ordinateur, jamais en ligne.")


utilisateur = auth.utilisateur_courant()
if utilisateur is None:
    page_acc = st.Page("pages/accessibilite.py", title="Accessibilité", icon=":material/accessibility:")
    page = st.navigation(
        [st.Page(page_connexion, title="Connexion", icon="🔑", default=True), page_acc], position="hidden"
    )
    page.run()
    st.divider()
    with st.container(horizontal=True):
        st.page_link(page_acc, label="Accessibilité · הצהרת נגישות", icon=":material/accessibility:")
        st.caption(f"Version {VERSION}")
    st.stop()

st.session_state["utilisateur"] = utilisateur

pages = [
    st.Page("pages/accueil.py", title="Accueil", icon=":material/home:", default=True),
    st.Page("pages/menu_semaine.py", title="Menu", icon=":material/restaurant:"),
    st.Page("pages/comparateur.py", title="Prix", icon=":material/storefront:"),
    st.Page("pages/courses.py", title="Courses", icon=":material/shopping_cart:"),
    st.Page("pages/preferences.py", title="Profil", icon=":material/tune:"),
]
# Pages sans entrée dans la barre de navigation (on y arrive par un lien ou un bouton).
pages_cachees = [
    st.Page("pages/onboarding.py", title="Bienvenue", icon=":material/waving_hand:"),
    st.Page("pages/decouvrir.py", title="Découvrir", icon=":material/favorite:"),
]
page_acc = st.Page("pages/accessibilite.py", title="Accessibilité", icon=":material/accessibility:")
page = st.navigation(pages + pages_cachees + [page_acc], position="hidden")

# En-tête fixe (bureau) : logo, onglets, menu du compte. Barre du bas (téléphone) : 5 icônes, rien ne passe à la ligne.
ONGLETS = pages[:4]
initiale = (utilisateur.get("nom") or utilisateur["email"])[:1].upper()
with st.container(horizontal=True, vertical_alignment="center", key="entete_app", gap="small"):
    st.markdown(
        '<div class="logo-app"><span aria-hidden="true">🥙</span> Panier de la semaine</div>', unsafe_allow_html=True
    )
    with st.container(horizontal=True, key="onglets", gap="small", width="stretch"):
        for p in ONGLETS:
            with st.container(
                key="onglet_actif" if p.url_path == page.url_path else f"onglet_{p.url_path}", width="content"
            ):
                st.page_link(p, label=p.title, icon=p.icon)
    with st.popover(initiale, help=f"Mon compte ({utilisateur['email']})", key="compte"):
        st.caption(utilisateur["email"])
        st.page_link(pages[4], label="Profil", icon=":material/tune:")
        st.page_link(page_acc, label="Accessibilité", icon=":material/accessibility:")
        if st.button("Se déconnecter", icon=":material/logout:", type="tertiary", key="quitter"):
            auth.deconnexion()

with st.container(horizontal=True, key="nav_bas", gap="small"):
    for p in pages:
        with st.container(key="bas_actif" if p.url_path == page.url_path else f"bas_{p.url_path}"):
            st.page_link(p, label=p.title, icon=p.icon)

cx.bandeau_prix_fictifs()
page.run()
st.divider()
st.caption(f"Panier de la semaine · version {VERSION}" + (" · prix fictifs" if donnees.prix()["fictif"] else ""))
