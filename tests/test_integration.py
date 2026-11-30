"""Tests d'intégration de l'API (S3/S4) — le modèle doit être entraîné au préalable."""
import os

import pytest
from fastapi.testclient import TestClient

from app.main import app
from incidents_app.predict import chemin_modele

pytestmark = pytest.mark.skipif(
    not chemin_modele().exists(),
    reason="Modèle absent : lancez python src/train.py",
)

CLE_TEST = "cle-client-des-tests-integration"


@pytest.fixture(scope="module")
def client():
    """Le 'with' déclenche le lifespan : le modèle est chargé une fois."""
    precedent = os.environ.get("API_KEYS")
    os.environ["API_KEYS"] = f"{CLE_TEST}:client"
    headers = {"X-API-Key": CLE_TEST}
    with TestClient(app, headers=headers) as c:
        yield c
    if precedent is None:
        os.environ.pop("API_KEYS", None)
    else:
        os.environ["API_KEYS"] = precedent


def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "OK"
    assert "model" in response.json()


def test_predict_endpoint(client):
    response = client.post("/predict", json={"text": "Network connection error"})
    assert response.status_code == 200
    body = response.json()
    assert "label" in body
    assert "score" in body
    assert body["status"] in {"VALIDE", "A_VERIFIER"}


def test_predict_texte_vide_422(client):
    assert client.post("/predict", json={"text": ""}).status_code == 422
    assert client.post("/predict", json={"text": "   "}).status_code == 422


def test_predict_champ_manquant_422(client):
    assert client.post("/predict", json={}).status_code == 422



class ModeleEnPanne:
    model_name = "modèle en panne (test)"

    def predict(self, text: str) -> dict:
        raise RuntimeError("secret interne : /chemin/serveur")


def test_modele_en_panne_repond_500_sans_detail(client):
    # pas de monkeypatch : son undo supprime l'attribut de app.state au lieu de le restaurer
    vrai = app.state.classifier
    app.state.classifier = ModeleEnPanne()
    try:
        reponse = client.post("/predict", json={"text": "printer broken"})
    finally:
        app.state.classifier = vrai
    assert reponse.status_code == 500
    assert "secret" not in reponse.text
