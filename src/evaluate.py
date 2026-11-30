"""Mesure des indicateurs métier (docs/semaine1/1-descriptif.md, section 1.8).

Usage, modèle entraîné et runbooks présents :
  python src/evaluate.py --csv data/all_tickets_processed_improved_v3.csv

Rejoue le même découpage que train.py (stratifié, graine 42), puis ajoute à
models/metrics.json : couverture, précision sur les tickets couverts, taux
global, pertinence des runbooks sur le jeu d'or et latences p95. La CI relit
ce fichier sans avoir le modèle (tests/test_metriques.py). Ajoute aussi la référence
de dérive (semaine 11) et une démonstration lot sain / lot dérivé.
"""

from __future__ import annotations

import argparse
import csv
import json
import time
from collections import Counter
from itertools import pairwise
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.model_selection import train_test_split

from incidents_app.agent import IncidentAgent
from incidents_app.derive import comparer, signaux
from incidents_app.predict import SEUIL_ABSTENTION, charger_modele
from train import (  # type: ignore[import-not-found]  # lancé comme script
    GRAINE,
    METRIQUES_DEFAULT,
    MODELE_DEFAULT,
    RACINE,
    EntreeData,
    _valider_df,
    charger_csv,
)

JEU_OR = RACINE / "tests" / "jeu_or.csv"


def _p95_ms(fonction, textes: list[str]) -> float:
    durees = []
    for texte in textes:
        debut = time.perf_counter()
        fonction(texte)
        durees.append(time.perf_counter() - debut)
    return round(float(np.percentile(durees, 95)) * 1000, 2)


TRANCHES = [0.0, 0.4, 0.6, 0.7, 0.8, 0.9, 1.0001]


def calibration(scores: np.ndarray, labels: np.ndarray, vrais: np.ndarray) -> list[dict[str, Any]]:
    """Justesse réelle par tranche de confiance : un score de 0,8 ne vaut pas 80 % de bonnes
    réponses tant qu'on ne l'a pas mesuré. Bornes : [bas, haut[ ; le seuil 0,60 ouvre une tranche."""
    lignes = []
    for bas, haut in pairwise(TRANCHES):
        dedans = (scores >= bas) & (scores < haut)
        if dedans.any():
            lignes.append({"tranche": f"[{bas:.1f} ; {min(haut, 1.0):.1f}]" if haut > 1 else f"[{bas:.1f} ; {haut:.1f}[",
                           "n": int(dedans.sum()),
                           "confiance_moyenne": round(float(scores[dedans].mean()), 4),
                           "justesse": round(float((labels[dedans] == vrais[dedans]).mean()), 4)})
    return lignes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", required=True)
    parser.add_argument("--modele", default=str(MODELE_DEFAULT))
    parser.add_argument("--metrics", default=str(METRIQUES_DEFAULT))
    args = parser.parse_args()

    cols = EntreeData()
    df = _valider_df(charger_csv(Path(args.csv)), cols=cols)
    y = df[cols.y_col].astype(str)
    _, x_test, _, y_test = train_test_split(
        df[cols.x_col], y, test_size=0.2, random_state=GRAINE, stratify=y
    )
    modele = charger_modele(Path(args.modele))
    proba = modele.predict_proba(x_test.tolist())
    scores = proba.max(axis=1)
    labels = modele.classes_[proba.argmax(axis=1)]
    couverts = scores >= SEUIL_ABSTENTION
    vrais = y_test.to_numpy()

    agent = IncidentAgent(modele_path=Path(args.modele))
    agent.rag.charger_ou_indexer()
    jeu = list(csv.DictReader(JEU_OR.open(encoding="utf-8")))
    reponses = [(ligne["attendu"], agent.resoudre(ligne["text"])) for ligne in jeu]
    resolus = [(attendu, r) for attendu, r in reponses if r["statut"] == "VALIDE"]
    bons = sum(r["sources"][0]["chemin"].endswith(f"{attendu}.md") for attendu, r in resolus)

    echantillon = x_test.tolist()[:200]
    mesures: dict[str, Any] = {
        "seuil_abstention": SEUIL_ABSTENTION,
        "couverture": round(float(couverts.mean()), 4),
        "precision_couverts": round(float((labels[couverts] == vrais[couverts]).mean()), 4),
        "taux_global": round(float((labels == vrais).mean()), 4),
        "calibration": calibration(scores, labels, vrais),
        "jeu_or_n": len(jeu),
        "jeu_or_resolus": len(resolus),
        "pertinence_runbook": round(bons / len(resolus), 4) if resolus else 0.0,
        "sources_citees_valides": round(
            sum(bool(r["sources"]) for _, r in resolus) / len(resolus), 4
        ) if resolus else 0.0,
        "latence_p95_ms_predict": _p95_ms(lambda t: modele.predict_proba([t]), echantillon),
        "latence_p95_ms_resolve": _p95_ms(agent.resoudre, echantillon[:50]),
    }

    # Dérive (semaine 11) : référence figée sur 2 000 tickets de test, puis deux lots de 145
    textes = x_test.tolist()
    reference = signaux(textes[:2000], modele)
    lot = textes[2000:2145]
    frequents = {m for m, _ in Counter(w for t in lot for w in t.split() if len(w) > 3).most_common(12)}
    # dérive injectée : les 12 mots les plus fréquents remplacés par des termes jamais vus
    lot_derive = [" ".join("zq" + w[::-1] if w in frequents else w for w in t.split()) for t in lot]
    mesures["reference_derive"] = reference
    mesures["derive_demo"] = {
        "sain": comparer(signaux(lot, modele), reference),
        "derive": comparer(signaux(lot_derive, modele), reference),
    }

    chemin = Path(args.metrics)
    metriques = json.loads(chemin.read_text(encoding="utf-8")) if chemin.exists() else {}
    metriques.update(mesures)
    chemin.write_text(json.dumps(metriques, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in mesures.items() if k != "derive_demo"}, indent=2, ensure_ascii=False))
    print("dérive :", {k: (v["ecarts"], v["alerte"]) for k, v in mesures["derive_demo"].items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
