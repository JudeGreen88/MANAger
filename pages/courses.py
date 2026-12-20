import streamlit as st

from components import carte_recette, theme
from core import contexte as cx
from core import donnees
from services import calculs, magasins

prefs = cx.preferences()
semaine, plats = cx.menu_courant()
theme.entete("Liste de courses", "Quantités additionnées sur toute la semaine, rangées par rayon.")
cx.bandeau_prix_fictifs()

if not plats:
    st.info("Créez d'abord votre menu.")
    st.stop()

catalogue = donnees.catalogue()
recettes = cx.recettes()

sans_cuisines = st.toggle("Ne pas compter les plats déjà cuisinés", value=True)
a_acheter = [p for p in plats if not (sans_cuisines and p["cuisine"])]
besoins = calculs.besoins_semaine(a_acheter, recettes, prefs["nb_personnes"])
if not besoins:
    st.success("Rien à acheter 🎉")
    st.stop()

comp = calculs.comparer_chaines(besoins, catalogue, donnees.prix()["chaines"])
noms = list(donnees.CHAINES)
chaine = (
    st.segmented_control(
        "Magasin",
        noms,
        default=comp["moins_chere"] or noms[0],
        width="stretch",
        format_func=lambda c: ("🏆 " if c == comp["moins_chere"] else "") + donnees.CHAINES[c],
    )
    or noms[0]
)
pa = comp["paniers"][chaine]

coches = sum(st.session_state.get(f"achat_{semaine}_{lg['id']}", False) for lg in pa["lignes"])
theme.carte(
    f'<div class="carte-titre">Total chez {donnees.CHAINES[chaine]}</div>'
    f'<div class="carte-valeur">{cx.shekels(pa["total"])}</div>'
    f'<div class="carte-sous">{coches} / {len(pa["lignes"])} produits dans le panier</div>'
    + carte_recette.bloc_magasin(mag := magasins.trouver(chaine, prefs["magasins"].get(chaine)))
)
if mag:
    with st.container(horizontal=True, gap="small"):
        st.link_button("Itinéraire", magasins.lien_itineraire(mag), icon=":material/directions:", type="primary")
        st.link_button("Voir sur la carte", magasins.lien_carte(mag), icon=":material/map:")

rayons = {}
for ligne in pa["lignes"]:
    rayons.setdefault(catalogue[ligne["id"]]["categorie"], []).append(ligne)
for rayon in sorted(rayons):
    with st.container(border=True):
        st.markdown(f"**{rayon}**")
        for lg in rayons[rayon]:
            prix = "prix inconnu" if lg["cout"] is None else cx.shekels(lg["cout"])
            st.checkbox(
                f"{catalogue[lg['id']]['emoji']} **{lg['nom']}** · {lg['a_acheter']} · {prix}",
                key=f"achat_{semaine}_{lg['id']}",
            )
            # Nom hébreu hors du libellé : une case à cocher ne peut pas porter lang="he".
            st.markdown(f'<div class="nom-he">{theme.hebreu(lg["nom_he"])}</div>', unsafe_allow_html=True)

texte = f"Courses — {donnees.CHAINES[chaine]}\n" + "\n".join(
    f"[ ] {lg['nom']} / {lg['nom_he']} : {lg['a_acheter']}" for lg in pa["lignes"]
)
st.download_button(
    "Télécharger la liste", texte, file_name=f"courses_{semaine}.txt", icon=":material/download:", width="stretch"
)
