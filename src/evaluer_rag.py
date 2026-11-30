"""Mesure du Mini-RAG sur son jeu d'or (tests/jeu_or_rag.csv), dense seul contre hybride.

Usage : python src/evaluer_rag.py

Pour chaque mode : bon passage en tête, sourçage (bon passage parmi les 3), refus hors
corpus, score minimal des bonnes réponses et score maximal hors corpus. Le seuil se
choisit dans l'écart entre ces deux familles ; il ne se devine pas.
Les mesures sont ajoutées à models/metrics.json (clé "rag").
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from incidents_app.rag import ALPHA, SEUIL_RAG, MiniRAG

RACINE = Path(__file__).resolve().parents[1]
JEU = RACINE / "tests" / "jeu_or_rag.csv"
METRIQUES = RACINE / "models" / "metrics.json"


def mesurer(rag: MiniRAG, lignes: list[dict[str, str]], seuil: float) -> dict[str, float]:
    dans = [l for l in lignes if l["reformulee"] != "hors_corpus"]
    hors = [l for l in lignes if l["reformulee"] == "hors_corpus"]
    tete, sources, scores_bons = 0, 0, []
    for l in dans:
        r = rag.rechercher(l["categorie"], l["requete"], k=3, seuil=0.0)
        sections = [x["section"] for x in r]
        tete += bool(sections) and sections[0] == l["section_attendue"]
        sources += l["section_attendue"] in sections
        if sections and sections[0] == l["section_attendue"]:
            scores_bons.append(r[0]["score"])
    scores_hors = [
        (rag.rechercher(None, l["requete"], k=1, seuil=0.0) or [{"score": 0.0}])[0]["score"] for l in hors
    ]
    reformulees = [l for l in dans if l["reformulee"] == "oui"]
    tete_ref = sum(
        (rag.rechercher(l["categorie"], l["requete"], k=1, seuil=0.0) or [{"section": ""}])[0]["section"]
        == l["section_attendue"]
        for l in reformulees
    )
    return {
        "bon_passage_en_tete": round(tete / len(dans), 4),
        "sourcage_top3": round(sources / len(dans), 4),
        "reformulees_en_tete": round(tete_ref / len(reformulees), 4) if reformulees else 0.0,
        "hors_corpus_refuses": round(sum(s < seuil for s in scores_hors) / len(hors), 4),
        "score_min_bonnes": round(min(scores_bons), 4) if scores_bons else 0.0,
        "score_max_hors_corpus": round(max(scores_hors), 4),
    }


def main() -> int:
    lignes = list(csv.DictReader(JEU.open(encoding="utf-8")))
    rag = MiniRAG().charger_ou_indexer()
    resultats = {}
    for nom, alpha in (("dense", 1.0), ("hybride", ALPHA)):
        rag.alpha = alpha
        resultats[nom] = mesurer(rag, lignes, SEUIL_RAG)
        print(nom, json.dumps(resultats[nom], ensure_ascii=False))
    rag.alpha = ALPHA
    h = resultats["hybride"]
    print(f"\nÉcart hybride : bonnes >= {h['score_min_bonnes']}, hors corpus <= {h['score_max_hors_corpus']}"
          f" ; seuil retenu {SEUIL_RAG}")
    metriques = json.loads(METRIQUES.read_text(encoding="utf-8")) if METRIQUES.exists() else {}
    metriques["rag"] = {"seuil": SEUIL_RAG, "alpha": ALPHA, "n_questions": len(lignes), **resultats}
    METRIQUES.write_text(json.dumps(metriques, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
