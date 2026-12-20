"""Étiquettes (badges) d'une recette : cacherout, végé, sans gluten, durée, IA."""

from .theme import deco

NOMS_CACHEROUT = {"parve": "Parvé", "halavi": "Halavi", "bassari": "Bassari"}


def chips(props: dict, minutes: int | None = None, ia: bool = False) -> str:
    out = [f'<span class="chip {props["cacherout"]}">{NOMS_CACHEROUT.get(props["cacherout"], "?")}</span>']
    if props["vegetarien"]:
        out.append(f'<span class="chip">{deco("🌱 ")}Végé<span class="sr-only">tarien</span></span>')
    if props["sans_gluten"]:
        out.append('<span class="chip">Sans gluten</span>')
    if minutes:
        out.append(f'<span class="chip">{deco("⏱ ")}<span class="sr-only">Durée : </span>{minutes} min</span>')
    if ia:
        out.append(f'<span class="chip">{deco("🤖 ")}<span class="sr-only">Recette créée par l\'</span>IA</span>')
    return f'<div class="chips">{"".join(out)}</div>'
