"""Contrat de performance : models/metrics.json est versionné, la CI le relit sans le modèle.

Seuils fixés avant de construire (docs/semaine1/1-descriptif.md, section 1.8).
Historique : avec C=1, couverture 0,636 et pertinence 0,818 étaient sous le seuil ;
la grille MLflow (src/experiences.py) a retenu C=4, qui tient les sept seuils.
"""
import json
from pathlib import Path

METRIQUES = json.loads(
    (Path(__file__).resolve().parents[1] / "models" / "metrics.json").read_text(encoding="utf-8")
)


def test_f1_macro_au_dessus_du_seuil():
    assert METRIQUES["f1_macro"] >= 0.85


def test_precision_sur_tickets_couverts():
    assert METRIQUES["precision_couverts"] >= 0.90


def test_taux_global_de_qualification():
    assert METRIQUES["taux_global"] >= 0.80


def test_toute_reponse_valide_cite_sa_source():
    assert METRIQUES["sources_citees_valides"] == 1.0


def test_latence_p95_sous_100_ms():
    assert METRIQUES["latence_p95_ms_predict"] < 100
    assert METRIQUES["latence_p95_ms_resolve"] < 100


def test_couverture_automatique():
    assert METRIQUES["couverture"] >= 0.70


def test_pertinence_runbook_jeu_or():
    assert METRIQUES["pertinence_runbook"] >= 0.90


def test_rag_refuse_hors_corpus_et_cite_le_bon_passage():
    rag = METRIQUES["rag"]["hybride"]
    assert rag["hors_corpus_refuses"] == 1.0
    assert rag["sourcage_top3"] >= 0.90
    # le seuil se trouve dans l'écart entre les deux familles de scores
    assert rag["score_max_hors_corpus"] < METRIQUES["rag"]["seuil"] < rag["score_min_bonnes"]


def test_le_modele_livre_est_celui_choisi_sur_la_validation():
    """Le réglage vient de la validation, jamais du test : le test ne mesure que le modèle retenu."""
    assert "validation" in METRIQUES["experiences_mesure"]
    retenue, livree = METRIQUES["experience_retenue"], METRIQUES["configuration"]
    assert retenue["classifieur"] == livree["classifieur"]
    assert float(retenue["C"]) == float(livree["C"]) and int(retenue["ngram_max"]) == livree["ngram_max"]


def test_calibration_mesuree_et_seuil_prudent():
    """Le score est vérifié contre la justesse réelle ; au-dessus de 0,60, la justesse dépasse 0,75."""
    tranches = METRIQUES["calibration"]
    assert sum(t["n"] for t in tranches) == METRIQUES["n_test"]
    justesses = [t["justesse"] for t in tranches]
    assert justesses == sorted(justesses)  # plus le score monte, plus le modèle a raison
    assert all(t["justesse"] >= 0.75 for t in tranches if t["confiance_moyenne"] >= 0.60)
