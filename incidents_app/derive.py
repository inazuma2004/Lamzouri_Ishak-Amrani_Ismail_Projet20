"""Surveillance de la dérive sans étiquettes (semaine 11).

En production, personne ne dit si la prédiction d'hier était juste : on surveille des
signaux calculables sur les seules entrées et sorties, comparés à une référence figée
à l'entraînement (models/metrics.json, clé "reference_derive"), jamais au lot précédent.

L'alerte écoute le vocabulaire, pas la confiance : un mot inconnu n'est pas troublant,
il est absent ; le vecteur perd une composante et le modèle tranche avec plus
d'assurance sur moins d'information. La confiance peut donc monter pendant la dérive.
Une alerte déclenche une campagne d'étiquetage, pas un réentraînement automatique.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from incidents_app.predict import SEUIL_ABSTENTION

SEUIL_ALERTE = 0.03  # écart de taux hors vocabulaire qui déclenche l'alerte
LOT_MINIMAL = 20  # en dessous, le bruit d'échantillonnage domine


def signaux(textes: list[str], modele: Any) -> dict[str, float]:
    tfidf = modele.named_steps["tfidf"]
    vocabulaire, decouper = tfidf.vocabulary_, tfidf.build_tokenizer()
    mots = [m for t in textes for m in decouper(t.lower())]
    proba = modele.predict_proba(textes).max(axis=1)
    return {
        "n": len(textes),
        "hors_vocabulaire": round(sum(m not in vocabulaire for m in mots) / max(len(mots), 1), 4),
        "confiance_moyenne": round(float(np.mean(proba)), 4),
        "taux_abstention": round(float(np.mean(proba < SEUIL_ABSTENTION)), 4),
    }


def comparer(lot: dict[str, float], reference: dict[str, float]) -> dict[str, Any]:
    ecarts = {k: round(lot[k] - reference[k], 4) for k in ("hors_vocabulaire", "confiance_moyenne", "taux_abstention")}
    return {
        "lot": lot,
        "reference": reference,
        "ecarts": ecarts,
        "alerte": lot["n"] >= LOT_MINIMAL and ecarts["hors_vocabulaire"] > SEUIL_ALERTE,
        "lot_suffisant": lot["n"] >= LOT_MINIMAL,
    }
