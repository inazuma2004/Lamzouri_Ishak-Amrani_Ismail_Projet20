"""Cas limites (push S3-1) : un test par cas, sur le contrat versionné /v1.

Entrée vide, faite d'espaces ou trop longue ; confiance faible (abstention) ; ticket non anglais ;
modèle absent. Le modèle de langue indisponible est couvert par tests/test_redaction.py.
"""

import os

import pytest
from fastapi.testclient import TestClient

from app.main import app

CLE_TEST = "cle-client-des-tests-limites"


@pytest.fixture
def client():
    precedent = os.environ.get("API_KEYS")
    os.environ["API_KEYS"] = f"{CLE_TEST}:client"
    with TestClient(app, headers={"X-API-Key": CLE_TEST}) as c:
        yield c
    if precedent is None:
        os.environ.pop("API_KEYS", None)
    else:
        os.environ["API_KEYS"] = precedent


def test_texte_trop_long_422(client):
    # Dépasse 2000 caractères (ancienne route, conservée pour les clients existants)
    response = client.post("/predict", json={"text": "a" * 2001})
    assert response.status_code == 422


def test_texte_vide_422(client):
    response = client.post("/predict", json={"text": "   "})
    assert response.status_code == 422


@pytest.mark.parametrize("texte", ["", "   \n\t ", "a" * 2001])
def test_v1_entree_invalide_refusee_au_format_stable(client, texte):
    """Vide, fait d'espaces ou trop long : 422 et code stable, jamais une erreur 500."""
    r = client.post("/v1/predict", json={"text": texte})
    assert r.status_code == 422
    assert r.json()["erreur"]["code"] == "ENTREE_INVALIDE"


def test_confiance_faible_le_ticket_part_chez_un_humain(client):
    """Des mots absents du vocabulaire donnent un score faible : abstention, aucune procédure citée."""
    r = client.post("/v1/resolve", json={"text": "zzqx wqpv kkjh plmo"})
    assert r.status_code == 200
    corps = r.json()
    assert corps["statut"] == "A_VERIFIER"
    assert corps["action_humaine"] is True
    assert corps["sources"] == []


def test_ticket_non_anglais_part_chez_un_humain(client):
    r = client.post("/v1/predict", json={"text": "Mon compte est bloqué depuis ce matin et je ne peux pas travailler"})
    assert r.status_code == 200
    assert r.json()["status"] == "A_VERIFIER"
    assert r.json()["raison"] == "langue"


def test_modele_absent_503_et_non_500(client):
    classifier = app.state.classifier
    del app.state.classifier
    try:
        r = client.post("/v1/predict", json={"text": "printer is not printing"})
    finally:
        app.state.classifier = classifier
    assert r.status_code == 503
    assert r.json()["erreur"]["code"] == "MODELE_INDISPONIBLE"
