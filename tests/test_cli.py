"""Tests de l'interface en ligne de commande (CLI) `incidents`.

Couvre : `incidents --version`, `incidents predict` (succès + modèle introuvable).
"""
from __future__ import annotations

from click.testing import CliRunner

from incidents_app.cli import main


def test_cli_version():
    """La commande --version affiche incidents-app 0.6.0."""
    runner = CliRunner()
    result = runner.invoke(main, ["--version"])
    assert result.exit_code == 0
    assert "incidents-app 1.2.0" in result.output


def test_cli_predict_sans_modele(monkeypatch, tmp_path):
    """Sans modèle disponible, incidents predict quitte avec code 1 et message d'erreur."""
    runner = CliRunner()
    # Forcer le chemin du modèle vers un fichier inexistant
    monkeypatch.setenv("INCIDENTS_MODELE", str(tmp_path / "inexistant.joblib"))
    result = runner.invoke(main, ["predict", "Impossible de se connecter au VPN"])
    assert result.exit_code == 1
    assert "modèle introuvable" in result.output.lower() or "introuvable" in result.output.lower()


def test_cli_resolve_sans_modele(monkeypatch, tmp_path):
    monkeypatch.setenv("INCIDENTS_MODELE", str(tmp_path / "inexistant.joblib"))
    result = CliRunner().invoke(main, ["resolve", "printer broken"])
    assert result.exit_code == 1 and "introuvable" in result.output.lower()


def test_cli_liste_les_commandes():
    sortie = CliRunner().invoke(main, ["--help"]).output
    assert all(c in sortie for c in ("predict", "resolve", "index", "serve", "ui"))


def test_cli_texte_vide_code_2_sans_trace():
    for commande in ("predict", "resolve"):
        r = CliRunner().invoke(main, [commande, "   "])
        assert r.exit_code == 2 and "erreur : texte vide" in r.output
        assert "Traceback" not in r.output


def test_utilisateur_creer_puis_lister(tmp_path, monkeypatch):
    from click.testing import CliRunner

    from incidents_app.cli import main
    monkeypatch.setenv("INCIDENTS_UTILISATEURS", str(tmp_path / "comptes.json"))
    r = CliRunner().invoke(main, ["utilisateur", "creer", "chef", "--role", "admin"],
                           input="Admin-cli-2026!\nAdmin-cli-2026!\n")
    assert r.exit_code == 0 and "rôle admin" in r.output and "Admin-cli-2026!" not in r.output
    r = CliRunner().invoke(main, ["utilisateur", "creer", "faible"], input="court\ncourt\n")
    assert r.exit_code == 2
    assert "chef" in CliRunner().invoke(main, ["utilisateur", "lister"]).output
