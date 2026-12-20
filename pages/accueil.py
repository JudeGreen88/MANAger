import html
from datetime import date

import streamlit as st

from components import carte_recette, fiche, theme
from core import contexte as cx
from core import db, donnees
from services import calculs, magasins, menu, regles

u = cx.utilisateur()
prenom = u["nom"].split("@")[0].split(" ")[0].capitalize()
theme.entete(f"Bonjour {prenom} 👋", "Voici votre semaine en un coup d'œil.")
cx.bandeau_prix_fictifs()

prefs = db.lire_preferences(u["id"])
if prefs is None:
    theme.etat_vide(
        "👋", "Bienvenue !", "Commençons par votre profil : budget, personnes et préférences, en 30 secondes."
    )
    st.page_link("pages/onboarding.py", label="C'est parti", icon=":material/arrow_forward:")
    st.stop()

semaine, plats = cx.menu_courant()
if not plats:
    theme.etat_vide("🍽️", "Votre menu de la semaine vous attend", "7 dîners choisis selon votre budget et vos goûts.")
    st.page_link("pages/menu_semaine.py", label="Créer mon menu", icon=":material/arrow_forward:")
    st.stop()

catalogue = donnees.catalogue()
recettes = cx.recettes()
aujourdhui = (date.today().weekday() + 1) % 7  # dimanche = 0, comme en Israël
prix_chaines = donnees.prix()["chaines"]

# --- Progression de la semaine : une pastille par jour ---
pastilles = []
for i, p in enumerate(plats):
    if p["recette_id"] is None:
        etat, texte = "vide", "pas de dîner"
    elif p["cuisine"]:
        etat, texte = "fait", "cuisiné"
    else:
        etat, texte = "prevu", "prévu"
    auj = " auj" if i == aujourdhui else ""
    suite = ", aujourd'hui" if i == aujourdhui else ""
    pastilles.append(
        f'<li class="jour-pastille {etat}{auj}"><span aria-hidden="true">{menu.JOURS[i][:3]}</span>'
        f'<span class="sr-only">{menu.JOURS[i]} : {texte}{suite}</span>'
        f'<b aria-hidden="true">{"✔" if etat == "fait" else ("·" if etat == "vide" else "")}</b></li>'
    )
nb_plats = sum(p["recette_id"] is not None for p in plats)
nb_cuisines = sum(p["recette_id"] is not None and p["cuisine"] for p in plats)
st.markdown(f'<ol class="semaine" aria-label="Votre semaine">{"".join(pastilles)}</ol>', unsafe_allow_html=True)
st.progress(nb_cuisines / nb_plats if nb_plats else 0.0, text=f"{nb_cuisines} / {nb_plats} dîners cuisinés")

gauche, droite = st.columns([3, 2], gap="medium")

with gauche:
    plat = plats[aujourdhui]
    recette = recettes.get(plat["recette_id"])
    st.markdown('<h2 class="titre-section">Ce soir</h2>', unsafe_allow_html=True)
    with st.container(key="jour_auj_accueil"):
        st.markdown(
            carte_recette.carte_jour(
                menu.JOURS[aujourdhui],
                recette,
                regles.proprietes(recette, catalogue) if recette else None,
                catalogue,
                cout=(lambda c: "" if c is None else cx.shekels(c))(
                    menu.cout_plat(recette, catalogue, prix_chaines, prefs["nb_personnes"]) if recette else None
                ),
                cuisine=plat["cuisine"],
                aujourdhui=True,
            ),
            unsafe_allow_html=True,
        )
        if recette:
            with st.container(key="actions_accueil"):
                if st.button(
                    "Voir la recette de ce soir", icon=":material/menu_book:", type="primary", width="stretch"
                ):
                    c = menu.cout_plat(recette, catalogue, prix_chaines, prefs["nb_personnes"])
                    fiche.ouvrir(
                        recette, prefs["nb_personnes"], catalogue, "?" if c is None else cx.shekels(c), semaine, True
                    )

with droite:
    besoins = calculs.besoins_semaine(plats, recettes, prefs["nb_personnes"])
    comp = calculs.comparer_chaines(besoins, catalogue, prix_chaines)
    if comp["moins_chere"]:
        total = comp["paniers"][comp["moins_chere"]]["total"]
        theme.jauge_budget(total, prefs["budget"], cx.shekels(total), cx.shekels(abs(prefs["budget"] - total)))
        theme.carte(
            f'<div class="carte-titre">Magasin conseillé</div>'
            f'<div class="carte-valeur">🏆 {html.escape(donnees.CHAINES[comp["moins_chere"]])}</div>'
            f'<div class="carte-sous">{cx.shekels(comp["economie"])} économisés par rapport à '
            f'{donnees.CHAINES[comp["plus_chere"]]}</div>'
            + carte_recette.bloc_magasin(
                m := magasins.trouver(comp["moins_chere"], prefs["magasins"].get(comp["moins_chere"])),
                magasins.lien_itineraire(m) if m else "",
            ),
            "gagnant",
        )
    st.markdown('<h2 class="titre-section">Raccourcis</h2>', unsafe_allow_html=True)
    with st.container(key="raccourcis"):
        st.page_link("pages/menu_semaine.py", label="Voir le menu", icon=":material/restaurant:")
        st.page_link("pages/courses.py", label="Liste de courses", icon=":material/shopping_cart:")
        st.page_link("pages/decouvrir.py", label="Découvrir des recettes", icon=":material/favorite:")
