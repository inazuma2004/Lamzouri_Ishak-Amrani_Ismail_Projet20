"""Structure Docker (semaine 8) : lue dans les fichiers, sans démon Docker."""
import re
from pathlib import Path

import pytest
import yaml

RACINE = Path(__file__).resolve().parents[1]
IMAGES = {nom: (RACINE / "docker" / f"Dockerfile.{nom}").read_text(encoding="utf-8") for nom in ("api",)}
COMPOSE = yaml.safe_load((RACINE / "docker-compose.yml").read_text(encoding="utf-8"))
IGNORE = (RACINE / ".dockerignore").read_text(encoding="utf-8").splitlines()


@pytest.mark.parametrize("nom", IMAGES)
def test_image_de_base_figee(nom):
    for image in re.findall(r"^FROM (\S+)", IMAGES[nom], flags=re.MULTILINE):
        assert ":latest" not in image and re.search(r":\d+\.\d+\.\d+", image), image


@pytest.mark.parametrize("nom", IMAGES)
def test_non_root_avant_cmd(nom):
    texte = IMAGES[nom]
    assert "USER service" in texte and texte.index("USER service") < texte.index("CMD")


@pytest.mark.parametrize("nom", IMAGES)
def test_healthcheck_et_ecoute_sur_toutes_les_interfaces(nom):
    assert "HEALTHCHECK" in IMAGES[nom] and "0.0.0.0" in IMAGES[nom]


@pytest.mark.parametrize("nom", IMAGES)
def test_dependances_avant_le_code(nom):
    texte = IMAGES[nom]
    assert texte.index("pip install") < texte.index("COPY --chown=service app")
    assert texte.index("npm ci") < texte.index("COPY web ./")


def test_le_modele_n_entre_pas_dans_l_image():
    copies = re.findall(r"^COPY .*$", IMAGES["api"], flags=re.MULTILINE)
    assert not any("models" in c or ".joblib" in c for c in copies)
    assert {"models/", "*.joblib", ".env", ".git"} <= set(IGNORE)


def test_un_seul_service_publie_et_il_sert_l_interface():
    services = COMPOSE["services"]
    assert services["api"]["ports"] == ["8000:8000"]
    assert "ui" not in services
    assert "--from=interface" in IMAGES["api"] and "node_modules" not in IMAGES["api"]


def test_aucune_adresse_locale_dans_l_environnement():
    for service in COMPOSE["services"].values():
        for valeur in (service.get("environment") or {}).values():
            assert "localhost" not in str(valeur) and "127.0.0.1" not in str(valeur)


def test_modele_monte_en_lecture_seule():
    assert "./models:/app/models:ro" in COMPOSE["services"]["api"]["volumes"]


def test_agents_et_runbooks_entrent_dans_l_image():
    assert "!data/runbooks/*.md" in IGNORE and "!incidents_app/agents/*.md" in IGNORE


def test_la_commande_incidents_existe_dans_l_image():
    """Le README crée le premier compte par « docker compose exec api incidents ... »."""
    assert '/opt/venv/bin/incidents' in IMAGES["api"] and 'python -m incidents_app' in IMAGES["api"]
