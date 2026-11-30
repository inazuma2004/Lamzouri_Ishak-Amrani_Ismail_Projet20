"""Commande `incidents` : --version, predict, resolve, index, serve, ui, utilisateur."""

import json
import sys

import click

from incidents_app import __version__
from incidents_app.predict import ModeleIntrouvable, charger_modele, predire


@click.group()
@click.version_option(__version__, prog_name="incidents-app", message="%(prog)s %(version)s")
def main():
    """Agent de résolution d'incidents IT."""


def _exiger_texte(texte: str) -> None:
    # Code 2 : erreur d'utilisation, comme click pour un argument manquant ; pas de trace Python
    if not texte.strip():
        click.echo("erreur : texte vide", err=True)
        sys.exit(2)


@main.command()
@click.argument("texte")
def predict(texte: str):
    """Catégorie, confiance et statut d'un ticket, sans serveur."""
    _exiger_texte(texte)
    try:
        modele = charger_modele()
    except ModeleIntrouvable as erreur:
        click.echo(f"Erreur : {erreur}", err=True)
        sys.exit(1)
    click.echo(json.dumps(predire(texte, modele), ensure_ascii=False))


@main.command()
@click.argument("texte")
def resolve(texte: str):
    """Mission complète de l'équipe d'agents : réponse, source citée, journal."""
    from incidents_app.agent import IncidentAgent

    _exiger_texte(texte)
    try:
        resultat = IncidentAgent().resoudre(texte)
    except ModeleIntrouvable as erreur:
        click.echo(f"Erreur : {erreur}", err=True)
        sys.exit(1)
    click.echo(f"{resultat['categorie']} ({resultat['score']:.0%}) · {resultat['priorite']['niveau']} · {resultat['statut']}")
    click.echo(resultat["resolution"])
    for s in resultat["sources"]:
        click.echo(f"Source : {s['source']}")
    for m in resultat["journal"]:
        click.echo(f"  {m['emetteur']} -> {m['destinataire']} | {m['sujet']} | {m['resume']}")


@main.command()
def index():
    """Reconstruit l'index des runbooks."""
    from incidents_app.rag import MiniRAG

    compte = MiniRAG().indexer_runbooks()
    click.echo(f"{sum(compte.values())} passages indexés : {compte}")


@main.command()
@click.option("--host", default="127.0.0.1", show_default=True)
@click.option("--port", default=8000, type=int, show_default=True)
def serve(host: str, port: int):
    """Lance l'API FastAPI avec uvicorn."""
    import uvicorn

    uvicorn.run("app.main:app", host=host, port=port)


@main.command()
@click.option("--port", default=8000, type=int, show_default=True)
def ui(port: int):
    """Lance l'API et ouvre l'interface web dans le navigateur."""
    import threading
    import webbrowser

    import uvicorn

    # le navigateur s'ouvre une fois le serveur lancé ; l'interface affiche « API injoignable » sinon
    threading.Timer(2.0, webbrowser.open, args=(f"http://127.0.0.1:{port}/",)).start()
    uvicorn.run("app.main:app", host="127.0.0.1", port=port)


@main.group()
def utilisateur():
    """Comptes de l'interface web (rôles user et admin), sur le poste qui héberge l'API."""
    from dotenv import load_dotenv

    load_dotenv()  # INCIDENTS_UTILISATEURS peut être fixé dans .env


def _comptes():
    from app import comptes

    return comptes


@utilisateur.command("creer")
@click.argument("identifiant")
@click.option("--role", type=click.Choice(["user", "admin"]), default="user", show_default=True)
@click.password_option("--mot-de-passe", prompt="Mot de passe (12 caractères minimum)",
                       confirmation_prompt="Confirmer le mot de passe")
def utilisateur_creer(identifiant: str, role: str, mot_de_passe: str):
    """Crée un compte ; le mot de passe est demandé sans écho (jamais sur la ligne de commande)."""
    comptes = _comptes()
    try:
        c = comptes.creer(identifiant, mot_de_passe, role)
    except ValueError as e:
        click.echo(f"erreur : {e}", err=True)
        sys.exit(2)
    click.echo(f"compte « {c['identifiant']} » créé, rôle {c['role']} ({comptes.chemin()})")


@utilisateur.command("lister")
def utilisateur_lister():
    """Liste les comptes : identifiant, rôle, état."""
    for c in _comptes().lister():
        click.echo(f"{c['identifiant']:<32} {c['role']:<6} {'actif' if c['actif'] else 'désactivé'}")


@utilisateur.command("desactiver")
@click.argument("identifiant")
def utilisateur_desactiver(identifiant: str):
    """Désactive un compte : ses sessions ouvertes sont révoquées immédiatement."""
    try:
        _comptes().modifier(identifiant, actif=False)
    except (KeyError, ValueError) as e:
        click.echo(f"erreur : {e}", err=True)
        sys.exit(2)
    click.echo(f"compte « {identifiant} » désactivé")
