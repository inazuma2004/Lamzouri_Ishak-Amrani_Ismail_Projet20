"""Priorité d'un ticket par règles métier : la logique est connue et doit être explicable.

Arbre de décision du cours : quand la logique est connue et stable, des règles suffisent ;
chaque priorité se justifie par les mots qui l'ont déclenchée (critère b).
"""

from __future__ import annotations

import re

REGLES: list[tuple[str, str, tuple[str, ...]]] = [
    ("P1", "impact large ou sécurité", (
        "outage", "all users", "everyone", "whole team", "security", "virus", "malware", "phishing",
        "breach", "hacked", "ransomware", "server down", "production down", "data loss")),
    ("P2", "utilisateur bloqué", (
        "cannot work", "locked", "blocked", "urgent", "asap", "not working", "failed", "cannot login",
        "cannot access", "cannot connect", "unable", "black screen", "not booting", "expired")),
    ("P4", "demande planifiable", (
        "request", "purchase", "order", "training", "information", "question", "renewal", "new starter")),
]
DEFAUT = ("P3", "incident standard")
# une demande d'achat ou de projet n'est jamais urgente, sauf incident de sécurité
PLAFOND_P3 = {"Purchase", "Internal Project", "Miscellaneous"}


def prioriser(texte: str, categorie: str | None = None) -> dict[str, object]:
    """Renvoie {'niveau', 'raison', 'mots'} : la première règle qui s'applique l'emporte."""
    t = " " + re.sub(r"\s+", " ", texte.lower()) + " "
    for niveau, raison, mots in REGLES:
        trouves = [m for m in mots if f" {m}" in t]
        if trouves:
            if categorie in PLAFOND_P3 and niveau == "P2":
                return {"niveau": "P3", "raison": f"{raison}, plafonné pour {categorie}", "mots": trouves}
            return {"niveau": niveau, "raison": raison, "mots": trouves}
    return {"niveau": DEFAUT[0], "raison": DEFAUT[1], "mots": []}
