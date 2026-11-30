"""Comptes et jetons : Argon2id, JWT Bearer, rôles user/admin, blocage, révocation, gestion admin."""
import time

import jwt
import pytest
from fastapi.testclient import TestClient

from app import comptes

SECRET = "secret-jwt-des-tests-unitaires-0123456789"
MDP_ADMIN = "Admin-des-tests-2026!"
MDP_USER = "Depannage-poste-2026"


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("INCIDENTS_UTILISATEURS", str(tmp_path / "utilisateurs.json"))
    monkeypatch.setenv("JWT_SECRET", SECRET)
    comptes._echecs.clear()
    comptes.creer("chef", MDP_ADMIN, "admin")
    comptes.creer("tech", MDP_USER, "user")
    return tmp_path


@pytest.fixture()
def client(env):
    from app.main import app
    with TestClient(app) as c:
        yield c


def _jeton(client, ident, mdp):
    r = client.post("/v1/auth/token", data={"username": ident, "password": mdp})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


# ------------------------------------------------------------------ module comptes
def test_mot_de_passe_jamais_en_clair(env):
    contenu = (env / "utilisateurs.json").read_text(encoding="utf-8")
    assert MDP_USER not in contenu and "$argon2id$" in contenu


@pytest.mark.parametrize(("mdp", "motif"), [
    ("court", "12 à 128"), ("x" * 129, "12 à 128"), ("tech-motdepasse-1", "identifiant"),
    ("aaaaaaaaaaaaab", "répétitif"),
])
def test_politique_de_mot_de_passe(env, mdp, motif):
    with pytest.raises(ValueError, match=motif):
        comptes.creer("tech2" if motif != "identifiant" else "tech", mdp, "user")


def test_identifiant_normalise_et_unique(env):
    with pytest.raises(ValueError, match="existe déjà"):
        comptes.creer("TECH", "Un-autre-mot-2026", "user")
    with pytest.raises(ValueError, match="identifiant"):
        comptes.creer("a b", "Un-autre-mot-2026", "user")


def test_blocage_apres_cinq_echecs(env):
    for _ in range(comptes.ESSAIS_MAX):
        with pytest.raises(comptes.AuthentificationRefusee):
            comptes.authentifier("tech", "mauvais-mot-de-passe")
    with pytest.raises(comptes.CompteBloque):
        comptes.authentifier("tech", MDP_USER)  # même le bon mot de passe attend la fin du blocage


def test_identifiant_inconnu_meme_message(env):
    with pytest.raises(comptes.AuthentificationRefusee, match="Identifiant ou mot de passe incorrect"):
        comptes.authentifier("personne", MDP_USER)


def test_il_reste_toujours_un_admin(env):
    with pytest.raises(ValueError, match="administrateur"):
        comptes.modifier("chef", role="user")


def test_jeton_expire_refuse(env):
    compte = comptes.authentifier("tech", MDP_USER)
    expire = jwt.encode({"sub": "tech", "role": "user", "ver": compte["version"], "iss": "incidents-app",
                         "iat": int(time.time()) - 3600, "exp": int(time.time()) - 60}, SECRET, algorithm="HS256")
    with pytest.raises(comptes.AuthentificationRefusee, match="expirée"):
        comptes.lire_jeton(expire)


def test_jeton_falsifie_refuse(env):
    faux = jwt.encode({"sub": "tech", "role": "admin", "ver": 1, "iss": "incidents-app",
                       "iat": int(time.time()), "exp": int(time.time()) + 60}, "autre-secret-" * 4, algorithm="HS256")
    with pytest.raises(comptes.AuthentificationRefusee, match="invalide"):
        comptes.lire_jeton(faux)


# ------------------------------------------------------------------ API
def test_connexion_renvoie_un_jeton_bearer(client):
    r = client.post("/v1/auth/token", data={"username": "tech", "password": MDP_USER})
    corps = r.json()
    assert r.status_code == 200 and corps["token_type"] == "bearer" and corps["role"] == "user"
    assert 0 < corps["expires_in"] <= 3600


def test_connexion_refusee_format_stable(client):
    r = client.post("/v1/auth/token", data={"username": "tech", "password": "faux-mot-de-passe"})
    assert r.status_code == 401 and r.json()["erreur"]["code"] == "NON_AUTHENTIFIE"


def test_user_utilise_l_application_mais_pas_l_administration(client):
    entetes = _jeton(client, "tech", MDP_USER)
    assert client.post("/v1/predict", json={"text": "vpn down"}, headers=entetes).status_code == 200
    assert client.get("/v1/auth/moi", headers=entetes).json()["identifiant"] == "tech"
    r = client.get("/v1/utilisateurs", headers=entetes)
    assert r.status_code == 403 and r.json()["erreur"]["code"] == "ACCES_REFUSE"


def test_admin_gere_les_comptes(client):
    entetes = _jeton(client, "chef", MDP_ADMIN)
    r = client.post("/v1/utilisateurs", headers=entetes,
                    json={"identifiant": "nouveau.tech", "mot_de_passe": "Nouveau-tech-2026", "role": "user"})
    assert r.status_code == 201 and r.json()["actif"] is True
    assert {c["identifiant"] for c in client.get("/v1/utilisateurs", headers=entetes).json()} == {
        "chef", "tech", "nouveau.tech"}
    r = client.patch("/v1/utilisateurs/inconnu", headers=entetes, json={"actif": False})
    assert r.status_code == 404 and r.json()["erreur"]["code"] == "INTROUVABLE"


def test_desactivation_revoque_la_session(client):
    session = _jeton(client, "tech", MDP_USER)
    admin = _jeton(client, "chef", MDP_ADMIN)
    assert client.patch("/v1/utilisateurs/tech", headers=admin, json={"actif": False}).status_code == 200
    r = client.post("/v1/predict", json={"text": "vpn down"}, headers=session)
    assert r.status_code == 401 and "révoquée" in r.json()["erreur"]["message"]


def test_admin_ne_peut_pas_se_desactiver(client):
    admin = _jeton(client, "chef", MDP_ADMIN)
    r = client.patch("/v1/utilisateurs/chef", headers=admin, json={"actif": False})
    assert r.status_code == 422


def test_changer_son_mot_de_passe(client):
    entetes = _jeton(client, "tech", MDP_USER)
    assert client.post("/v1/auth/mot-de-passe", headers=entetes,
                       json={"ancien": "pas-le-bon-mdp", "nouveau": "Nouveau-mot-2026"}).status_code == 403
    assert client.post("/v1/auth/mot-de-passe", headers=entetes,
                       json={"ancien": MDP_USER, "nouveau": "Nouveau-mot-2026"}).status_code == 204
    assert client.get("/v1/auth/moi", headers=entetes).status_code == 401  # ancienne session révoquée
    _jeton(client, "tech", "Nouveau-mot-2026")


def test_cle_api_toujours_acceptee_pour_les_scripts(client, monkeypatch):
    monkeypatch.setenv("API_KEYS", "cle-script-des-tests-unitaires:client")
    r = client.post("/v1/predict", json={"text": "vpn down"}, headers={"X-API-Key": "cle-script-des-tests-unitaires"})
    assert r.status_code == 200
    assert client.get("/v1/auth/moi", headers={"X-API-Key": "cle-script-des-tests-unitaires"}).status_code == 403


def test_en_tetes_de_securite(client):
    r = client.get("/health")
    assert r.headers["X-Frame-Options"] == "DENY" and r.headers["X-Content-Type-Options"] == "nosniff"
    assert "frame-ancestors 'none'" in r.headers["Content-Security-Policy"]
