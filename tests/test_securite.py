"""Tests de sécurisation de l'API par clé d'API (TP 2).

- /health reste public (sans clé).
- /predict et /resolve exigent l'en-tête X-API-Key (401 sinon).
- Une bonne clé client renvoie 200.
- Une mauvaise clé renvoie 401.
"""
import os

import pytest
from fastapi.testclient import TestClient

CLE_CLIENT = "cle-client-des-tests-unitaires"
CLE_ADMIN = "cle-admin-des-tests-unitaires"


@pytest.fixture(scope="module")
def client():
    """TestClient avec deux clés configurées dans l'environnement."""
    precedent = os.environ.get("API_KEYS")
    os.environ["API_KEYS"] = f"{CLE_CLIENT}:client,{CLE_ADMIN}:admin"
    from app.main import app
    with TestClient(app) as c:
        yield c
    if precedent is None:
        os.environ.pop("API_KEYS", None)
    else:
        os.environ["API_KEYS"] = precedent


def test_health_public_sans_cle(client):
    """Le point de santé est accessible sans clé d'API."""
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "OK"


def test_predict_sans_cle_401(client):
    """Sans en-tête X-API-Key, /predict refuse avec 401."""
    r = client.post("/predict", json={"text": "Cannot access the VPN"})
    assert r.status_code == 401
    assert "WWW-Authenticate" in r.headers


def test_predict_mauvaise_cle_401(client):
    """Une clé inconnue sur /predict renvoie 401."""
    r = client.post("/predict", json={"text": "Cannot access the VPN"},
                    headers={"X-API-Key": "cle-inconnue"})
    assert r.status_code == 401


def test_predict_bonne_cle_200(client):
    """Avec une clé client valide, /predict renvoie 200."""
    r = client.post("/predict", json={"text": "Cannot access the VPN"},
                    headers={"X-API-Key": CLE_CLIENT})
    assert r.status_code == 200
    body = r.json()
    assert "label" in body and "score" in body and "status" in body


def test_resolve_sans_cle_401(client):
    """Sans en-tête X-API-Key, /resolve refuse avec 401."""
    r = client.post("/resolve", json={"text": "Cannot access the VPN"})
    assert r.status_code == 401


def test_resolve_bonne_cle_200(client):
    """Avec une clé client valide, /resolve renvoie 200."""
    r = client.post("/resolve", json={"text": "Cannot access the VPN"},
                    headers={"X-API-Key": CLE_CLIENT})
    assert r.status_code == 200
    body = r.json()
    assert "categorie" in body and "statut" in body


def test_predict_texte_vide_422_meme_avec_cle(client):
    """Même authentifié, un texte vide est refusé en 422."""
    r = client.post("/predict", json={"text": ""},
                    headers={"X-API-Key": CLE_CLIENT})
    assert r.status_code == 422


def test_v1_meme_contrat_que_l_ancienne_route(client):
    corps = {"text": "Cannot access the VPN"}
    v1 = client.post("/v1/predict", json=corps, headers={"X-API-Key": CLE_CLIENT})
    ancien = client.post("/predict", json=corps, headers={"X-API-Key": CLE_CLIENT})
    assert v1.status_code == ancien.status_code == 200
    assert v1.json()["label"] == ancien.json()["label"]


def test_v1_erreurs_au_format_stable(client):
    r = client.post("/v1/predict", json={"text": "Cannot access the VPN"})
    assert r.status_code == 401 and r.json()["erreur"]["code"] == "NON_AUTHENTIFIE"
    r = client.post("/v1/predict", json={"text": ""}, headers={"X-API-Key": CLE_CLIENT})
    assert r.status_code == 422 and r.json()["erreur"]["code"] == "ENTREE_INVALIDE"


def test_anciennes_routes_marquees_depreciees(client):
    chemins = client.get("/openapi.json").json()["paths"]
    assert chemins["/predict"]["post"].get("deprecated") is True
    assert not chemins["/v1/predict"]["post"].get("deprecated")


def test_reindexation_reservee_a_l_admin(client):
    assert client.post("/v1/index").status_code == 401
    r = client.post("/v1/index", headers={"X-API-Key": CLE_CLIENT})
    assert r.status_code == 403 and r.json()["erreur"]["code"] == "ACCES_REFUSE"
    r = client.post("/v1/index", headers={"X-API-Key": CLE_ADMIN})
    assert r.status_code == 200 and r.json()["passages"] == 27


def test_l_api_sert_l_interface_web_a_la_racine(tmp_path):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from app.main import monter_interface

    vide = FastAPI()
    assert monter_interface(vide, tmp_path) is False  # pas de build : l'API démarre quand même
    (tmp_path / "index.html").write_text("<title>incidentsIT</title>", encoding="utf-8")
    application = FastAPI()

    @application.get("/health")
    def sante():
        return {"status": "OK"}

    assert monter_interface(application, tmp_path) is True
    client = TestClient(application)
    assert "incidentsIT" in client.get("/").text
    assert client.get("/health").json() == {"status": "OK"}  # les routes de l'API gardent la priorité
