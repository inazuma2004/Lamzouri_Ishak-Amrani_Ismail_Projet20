"""Routes ajoutées pour le projet : lot, explication, recherche, dérive, retours, supervision,
limitation de débit et journal sans texte personnel (semaine 11)."""
import csv
import logging
import os

import pytest
from fastapi.testclient import TestClient

from incidents_app.predict import chemin_modele

pytestmark = pytest.mark.skipif(not chemin_modele().exists(), reason="Modèle absent")

CLE = "cle-client-des-tests-avances"
TICKETS = ["my account is locked after failed login attempts", "printer paper jam",
           "mailbox full quota exceeded", "need a new laptop for a new starter"] * 6  # 24 tickets


@pytest.fixture(scope="module")
def client():
    precedent = os.environ.get("API_KEYS")
    os.environ["API_KEYS"] = f"{CLE}:client"
    from app.main import app
    with TestClient(app, headers={"X-API-Key": CLE}) as c:
        yield c
    os.environ.pop("API_KEYS") if precedent is None else os.environ.__setitem__("API_KEYS", precedent)


@pytest.fixture
def etat():
    """Modifie app.state et le restaure : monkeypatch.undo supprime l'attribut de State."""
    from app.main import app
    sauvegarde = {}

    def poser(nom, valeur):
        sauvegarde.setdefault(nom, getattr(app.state, nom))
        setattr(app.state, nom, valeur)

    yield poser
    for nom, valeur in sauvegarde.items():
        setattr(app.state, nom, valeur)


def test_info_publique(client):
    r = TestClient(client.app).get("/info")
    assert r.status_code == 200
    assert r.json()["seuil_abstention"] == 0.60 and len(r.json()["classes"]) >= 2


def test_lot_classe_chaque_ticket_et_resume(client):
    r = client.post("/predict/lot", json={"textes": ["printer broken", "   ", "vpn down"]})
    assert r.status_code == 200
    corps = r.json()
    assert len(corps["resultats"]) == 3 and corps["resultats"][1]["status"] == "REFUS"
    assert sum(corps["resume"].values()) == 3


def test_lot_trop_grand_422(client):
    assert client.post("/predict/lot", json={"textes": ["a"] * 501}).status_code == 422


def test_explication_additive(client):
    r = client.post("/explain", json={"text": "my account is locked after failed login attempts"})
    assert r.status_code == 200
    corps = r.json()
    assert corps["ecart_additivite"] < 1e-9
    assert all(" " not in c["terme"] for c in corps["contributions"])  # unigrammes seulement


def test_recherche_cite_et_refuse_hors_corpus(client):
    trouve = client.post("/search", json={"text": "account locked after failed login attempts"}).json()
    assert trouve["trouve"] and trouve["passages"][0]["source"].endswith("Compte verrouillé")
    assert client.post("/search", json={"text": "recipe for apple pie"}).json() == {"passages": [], "trouve": False}


def test_resolve_renvoie_le_journal_du_bus(client):
    corps = client.post("/resolve", json={"text": "my account is locked, I cannot work"}).json()
    assert corps["journal"][0]["sujet"] == "plan" and corps["journal"][-1]["sujet"] == "verdict"
    assert corps["priorite"]["niveau"] in {"P1", "P2", "P3", "P4"}


def test_derive_alerte_sur_le_vocabulaire(client, etat):
    from app.main import app
    from incidents_app.derive import signaux

    etat("metriques", {"reference_derive": signaux(TICKETS, app.state.classifier.pipeline)})
    sain = client.post("/drift", json={"textes": TICKETS}).json()
    derive = client.post("/drift", json={"textes": [t + " zqxw vbnm qwop" for t in TICKETS]}).json()
    assert not sain["alerte"] and derive["alerte"]
    assert derive["ecarts"]["hors_vocabulaire"] > 0.03


def test_derive_sans_reference_503(client, etat):
    etat("metriques", {})
    assert client.post("/drift", json={"textes": TICKETS}).status_code == 503


def test_retour_technicien_enregistre(client, monkeypatch, tmp_path):
    fichier = tmp_path / "retours.csv"
    monkeypatch.setenv("INCIDENTS_RETOURS", str(fichier))
    r = client.post("/feedback", json={"text": "printer jam", "categorie_predite": "INDETERMINE",
                                       "categorie_corrigee": "Hardware"})
    assert r.status_code == 201
    lignes = list(csv.DictReader(fichier.open(encoding="utf-8")))
    assert lignes[0]["Topic_group"] == "Hardware"


def test_retour_categorie_inconnue_422(client):
    r = client.post("/feedback", json={"text": "x", "categorie_predite": "A", "categorie_corrigee": "Cuisine"})
    assert r.status_code == 422


def test_stats_et_identifiant_de_requete(client):
    r = client.get("/stats")
    assert r.status_code == 200 and r.json()["requetes"] > 0
    assert len(r.headers["X-Request-ID"]) == 8


def test_limitation_de_debit_429(client, monkeypatch, etat):
    monkeypatch.setenv("RATE_LIMIT_PAR_MINUTE", "2")
    etat("fenetres", {})
    codes = [client.post("/predict", json={"text": "printer"}).status_code for _ in range(3)]
    assert codes == [200, 200, 429]


def test_journal_ne_contient_pas_le_ticket(client, caplog):
    with caplog.at_level(logging.INFO, logger="incident_api"):
        client.post("/predict", json={"text": "secret-personnel-dans-le-ticket"})
    assert "secret-personnel" not in caplog.text
