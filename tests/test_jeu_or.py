"""Jeu d'or : 20 tickets annotés par l'équipe (tests/jeu_or.csv).

Règle : un ticket VALIDE doit porter la bonne catégorie ; une abstention (A_VERIFIER)
n'est pas une erreur. Une erreur franche connue est déclarée dans la colonne
erreur_connue (xfail strict) : elle ne se cache pas, et sa disparition se voit.
Ces tests visent le modèle complet (models/incidents.joblib, hors Git) : ils sont
ignorés dans la CI, qui ne dispose que de l'échantillon.
"""
import csv
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
MODELE_COMPLET = RACINE / "models" / "incidents.joblib"
JEU_OR = Path(__file__).with_name("jeu_or.csv")

pytestmark = pytest.mark.skipif(
    not MODELE_COMPLET.exists(), reason="Modèle complet absent : lancez python src/train.py"
)

LIGNES = list(csv.DictReader(JEU_OR.open(encoding="utf-8")))


def _cas():
    for ligne in LIGNES:
        raison = (ligne.get("erreur_connue") or "").strip()
        marques = [pytest.mark.xfail(strict=True, reason=raison)] if raison else []
        yield pytest.param(ligne["text"], ligne["attendu"], marks=marques, id=ligne["text"][:40])


@pytest.fixture(scope="module")
def modele():
    from incidents_app.predict import charger_modele

    return charger_modele(MODELE_COMPLET)


def test_jeu_or_contient_vingt_tickets():
    assert len(LIGNES) >= 20


@pytest.mark.parametrize("texte,attendu", list(_cas()))
def test_ticket_du_jeu_or(modele, texte, attendu):
    from incidents_app.predict import predire

    resultat = predire(texte, modele)
    if resultat["status"] == "VALIDE":
        assert resultat["label"] == attendu
