import random
from datetime import date

import streamlit as st

from components import carte_recette, fiche, theme
from core import config, db, donnees
from core import contexte as cx
from services import calculs, formats, ia, menu, regles

u = cx.utilisateur()
prefs = cx.preferences()
catalogue = donnees.catalogue()
prix_chaines = donnees.prix()["chaines"]
recettes = cx.recettes()
semaine, plats = cx.menu_courant()
nb = prefs["nb_personnes"]

theme.entete("Menu de la semaine", f"{formats.semaine_du(semaine)} · {nb} personne{'s' if nb > 1 else ''}")
cx.bandeau_prix_fictifs()


def generer():
    nouveaux, msgs = menu.generer(recettes, prefs, catalogue, prix_chaines, graine=random.randrange(10**9))
    cx.sauver_menu(db.debut_semaine(), nouveaux)
    st.session_state["messages_menu"] = msgs
    st.toast("Nouveau menu prêt !", icon="🍽️")


def modifier(action: str, i: int):
    recette_id = plats[i]["recette_id"]
    if action == "retirer":
        cx.noter(recette_id, "retire")
        plats[i] = menu.nouveau_plat(None)
        st.toast("Plat retiré du menu", icon="🗑️")
    elif action == "cuisine":
        plats[i]["cuisine"] = not plats[i]["cuisine"]
        if plats[i]["cuisine"]:
            cx.noter(recette_id, "cuisine")
            st.toast("Bon appétit ! Dîner marqué comme cuisiné", icon="✅")
    cx.sauver_menu(semaine, plats)


def cout_txt(recette) -> str:
    c = menu.cout_plat(recette, catalogue, prix_chaines, nb)
    return "?" if c is None else cx.shekels(c)


FILTRES = {"moins_cher": "💰 Moins cher d'abord", "rapide": "⏱ 20 min max", "vege": "🌱 Végé"}


@st.dialog("Choisir un plat", width="medium")
def choisir_plat(i: int):
    st.caption(f"Pour {menu.JOURS[i].lower()} · seulement les plats compatibles avec votre profil")
    recherche = st.text_input(
        "Rechercher un plat ou un ingrédient",
        placeholder="ex. pâtes, poulet, lentilles…",
        label_visibility="collapsed",
        icon=":material/search:",
    )
    filtres = st.pills(
        "Filtres",
        list(FILTRES),
        selection_mode="multi",
        format_func=FILTRES.get,
        default=["moins_cher"],
        label_visibility="collapsed",
    )
    deja = {p["recette_id"] for p in plats}
    liste = [recettes[r] for r in menu.candidats(recettes, prefs, catalogue) if r not in deja]
    if recherche:
        mot = recherche.lower()
        liste = [
            r
            for r in liste
            if mot in r["nom"].lower() or any(mot in catalogue[x["id"]]["nom_fr"].lower() for x in r["ingredients"])
        ]
    if "rapide" in filtres:
        liste = [r for r in liste if r.get("minutes") and r["minutes"] <= 20]
    if "vege" in filtres:
        liste = [r for r in liste if regles.proprietes(r, catalogue)["vegetarien"]]
    if "moins_cher" in filtres:
        liste.sort(key=lambda r: menu.cout_plat(r, catalogue, prix_chaines, nb) or 0)
    else:
        liste.sort(key=lambda r: r["nom"])

    if not liste:
        st.info("Aucun plat ne correspond. Essayez moins de filtres, ou créez des recettes avec l'IA (bas de page).")
    for r in liste:
        with st.container(border=True):
            st.markdown(
                carte_recette.carte_plat(
                    "", r, regles.proprietes(r, catalogue), catalogue, prix=cout_txt(r), sous_prix="estimé"
                ),
                unsafe_allow_html=True,
            )
            if st.button("Choisir ce plat", key=f"choix_{r['id']}", icon=":material/check:", width="stretch"):
                if plats[i]["recette_id"]:
                    cx.noter(plats[i]["recette_id"], "change")
                plats[i] = menu.nouveau_plat(r["id"])
                cx.sauver_menu(semaine, plats)
                st.toast(f"« {r['nom']} » ajouté au menu", icon="✅")
                st.rerun()


if plats is None:
    theme.etat_vide(
        "🍽️",
        "Pas encore de menu",
        "On choisit 7 dîners selon votre profil et votre budget. Vous pourrez ensuite changer chaque plat.",
    )
    st.button("Proposer mon menu", type="primary", on_click=generer, icon=":material/auto_awesome:", width="stretch")
    st.stop()

for m in st.session_state.pop("messages_menu", []):
    st.info(m)

# --- Résumé : coût, budget restant, plats végé (calculés par le code) ---
besoins = calculs.besoins_semaine(plats, recettes, nb)
comp = calculs.comparer_chaines(besoins, catalogue, prix_chaines)
total = comp["paniers"][comp["moins_chere"]]["total"] if comp["moins_chere"] else 0.0
presents = [recettes[p["recette_id"]] for p in plats if p["recette_id"] in recettes]
nb_vege = sum(regles.proprietes(r, catalogue)["vegetarien"] for r in presents)
nb_cuisines = sum(p["cuisine"] and p["recette_id"] is not None for p in plats)
theme.resume_semaine(total, prefs["budget"], nb_vege, len(presents), nb_cuisines, cx.shekels)
if total > prefs["budget"]:
    st.error("Le menu dépasse votre budget : remplacez un plat cher (triez par « moins cher d'abord »).")

# --- Les 7 jours : grille responsive (CSS grid sur le conteneur « grille ») ---
aujourdhui = (date.today().weekday() + 1) % 7  # dimanche = 0, comme en Israël
with st.container(key="grille"):
    for i, plat in enumerate(plats):
        recette = recettes.get(plat["recette_id"])
        cle = f"jour_auj_{i}" if i == aujourdhui else f"jour_{i}"
        with st.container(key=cle):
            if recette is None:
                st.markdown(carte_recette.carte_jour(menu.JOURS[i], None, None, catalogue), unsafe_allow_html=True)
                with st.container(key=f"actions_{i}"):
                    if st.button("Ajouter un plat", key=f"aj{i}", icon=":material/add:", width="stretch"):
                        choisir_plat(i)
                continue
            props = regles.proprietes(recette, catalogue)
            st.markdown(
                carte_recette.carte_jour(
                    menu.JOURS[i],
                    recette,
                    props,
                    catalogue,
                    cout=cout_txt(recette),
                    cuisine=plat["cuisine"],
                    aujourdhui=i == aujourdhui,
                ),
                unsafe_allow_html=True,
            )
            if not regles.compatible(recette, prefs, catalogue):
                st.warning("Ce plat ne correspond plus à votre profil : changez-le.")
            with st.container(key=f"actions_{i}", horizontal=True, gap="small", vertical_alignment="center"):
                if st.button("Recette", key=f"vr{i}", icon=":material/menu_book:", type="primary"):
                    fiche.ouvrir(recette, nb, catalogue, cout_txt(recette), semaine, True)
                with st.popover("Plus", icon=":material/more_horiz:", help="Changer, marquer cuisiné ou retirer"):
                    if st.button("Changer de plat", key=f"re{i}", icon=":material/swap_horiz:", width="stretch"):
                        choisir_plat(i)
                    st.button(
                        "Marquer cuisiné" if not plat["cuisine"] else "Annuler « cuisiné »",
                        key=f"cu{i}",
                        icon=":material/check_circle:" if not plat["cuisine"] else ":material/undo:",
                        on_click=modifier,
                        args=("cuisine", i),
                        width="stretch",
                    )
                    st.markdown("**Retirer ce plat du menu ?**")
                    st.button(
                        "Oui, retirer",
                        key=f"rt{i}",
                        icon=":material/delete:",
                        on_click=modifier,
                        args=("retirer", i),
                        width="stretch",
                    )

st.caption(
    "Le coût du menu compte les paquets entiers à acheter ; le prix « estimé » d'un plat ne compte "
    "que la part utilisée (les restes servent pour d'autres repas)."
)

with st.popover("Refaire tout le menu", icon=":material/casino:", width="stretch"):
    st.write("Remplacer les 7 dîners par une nouvelle proposition ?")
    st.button("Oui, nouveau menu", on_click=generer, type="primary")

# --- Recettes créées par l'IA ---
with st.expander("🤖 Inventer de nouvelles recettes avec l'IA"):
    st.write(
        "L'IA invente des recettes **uniquement** avec les ingrédients du catalogue. "
        "Chaque recette est vérifiée par le code avant d'être acceptée (allergènes compris) ; "
        "les prix sont calculés par le code."
    )
    cle_api = config.secret("ANTHROPIC_API_KEY")
    if not cle_api:
        st.info("Ajoutez `ANTHROPIC_API_KEY` dans `.env` (ou `.streamlit/secrets.toml`) pour activer cette fonction.")
    else:
        combien = st.slider("Nombre de recettes", 1, 5, 3)
        if st.button("Inventer", type="primary", icon=":material/auto_awesome:"):
            import anthropic

            nouvelles, journal = [], []
            attente = theme.squelettes(min(combien, 3))
            try:
                nouvelles, journal = ia.creer_recettes(anthropic.Anthropic(api_key=cle_api), combien, prefs, catalogue)
            except ia.ErreurIA as e:
                st.error(str(e))
            except anthropic.APIStatusError as e:
                st.error(f"Erreur de l'API Claude ({e.status_code}).")
            except anthropic.APIConnectionError:
                st.error("Impossible de joindre l'API Claude (connexion).")
            attente.empty()
            for r in nouvelles:
                db.ajouter_recette_ia(u["id"], r)
            if nouvelles:
                st.success(
                    "Recettes ajoutées : "
                    + ", ".join(r["nom"] for r in nouvelles)
                    + ". Retrouvez-les avec « Changer de plat »."
                )
            if journal:
                st.code("\n".join(journal), language=None)
