"""Équipe d'agents (semaine 10) : tableau noir, agents spécialisés, orchestrateur borné.

Patron du cours : un orchestrateur exécute un pipeline à dépendances ; les agents
communiquent par un bus (tableau noir) ; une boucle producteur-vérificateur termine,
bornée par MAX_ITERATIONS. Chaque agent n'a que les compétences de son rôle.
Tout est déterministe et hors ligne ; seule la rédaction peut passer par Ollama
(redaction.py), avec retour automatique au mode extractif.

Règles : incidents_app/agents/MANUEL.md (humain) et MEMOIRE.md (appris).
"""

from __future__ import annotations

import os
import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from incidents_app import redaction
from incidents_app.predict import SEUIL_ABSTENTION, predire
from incidents_app.priorite import prioriser

DOSSIER_AGENTS = Path(__file__).resolve().parent / "agents"
MAX_ITERATIONS_DEFAUT = 3


# --------------------------------------------------------------------------- bus

@dataclass(frozen=True)
class Message:
    emetteur: str
    destinataire: str  # "*" : diffusion à tous
    sujet: str
    contenu: Any
    horodatage: str = field(default_factory=lambda: datetime.now().strftime("%H:%M:%S.%f")[:-3])


class Bus:
    """Tableau noir : publier ajoute, lire filtre par destinataire et sujet, journal rejoue."""

    def __init__(self) -> None:
        self._messages: list[Message] = []

    def publier(self, emetteur: str, destinataire: str, sujet: str, contenu: Any) -> None:
        self._messages.append(Message(emetteur, destinataire, sujet, contenu))

    def lire(self, destinataire: str, sujet: str) -> list[Message]:
        return [m for m in self._messages if m.sujet == sujet and m.destinataire in (destinataire, "*")]

    def dernier(self, destinataire: str, sujet: str) -> Any:
        messages = self.lire(destinataire, sujet)
        return messages[-1].contenu if messages else None

    def journal(self) -> list[dict[str, str]]:
        """Qui a dit quoi à qui ; jamais le texte du ticket (donnée personnelle possible)."""
        return [
            {"heure": m.horodatage, "emetteur": m.emetteur, "destinataire": m.destinataire,
             "sujet": m.sujet, "resume": _resumer(m)}
            for m in self._messages
        ]


def _resumer(m: Message) -> str:
    c = m.contenu
    if m.sujet == "ticket":
        return f"{len(c['texte'])} caractères"
    if m.sujet == "qualification":
        return f"{c['label']} ({c['score']:.2f}) {c['status']}"
    if m.sujet == "priorite":
        return f"{c['niveau']} : {c['raison']}"
    if m.sujet == "passages":
        return ", ".join(p["source"] for p in c) or "aucun passage au-dessus du seuil"
    if m.sujet == "reponse":
        return f"{len(c['sources'])} source(s), mode {c['mode']}"
    if m.sujet == "a_corriger":
        return "; ".join(c)
    if m.sujet == "verdict":
        return f"{c['decision']} en {c['iterations']} itération(s)"
    return str(c)[:80]


# --------------------------------------------------------------------------- mémoire

def lire_memoire(chemin: Path | None = None) -> dict[str, list[str]]:
    """Règles « - cle: v1, v2 » de MEMOIRE.md."""
    chemin = chemin or Path(os.environ.get("INCIDENTS_MEMOIRE", DOSSIER_AGENTS / "MEMOIRE.md"))
    regles: dict[str, list[str]] = {}
    for ligne in chemin.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^- ([a-z_]+): (.+)$", ligne.strip())
        if m:
            regles[m.group(1)] = [v.strip() for v in m.group(2).split(",")]
    return regles


# --------------------------------------------------------------------------- compétences (fonctions pures)

def _etapes(contenu: str) -> list[str]:
    return [ligne for ligne in contenu.splitlines() if re.match(r"^\d+\. ", ligne)]


def _escalade(contenu: str) -> str | None:
    return next((ligne for ligne in contenu.splitlines() if ligne.startswith("Escalade")), None)


def rediger_reponse(
    qualification: dict[str, Any], priorite: dict[str, Any], passages: list[dict[str, Any]],
    corrections: list[str],
) -> dict[str, Any]:
    """Réponse construite uniquement à partir des passages : le ticket n'y entre jamais."""
    if qualification["status"] != "VALIDE" or not passages:
        raison = {
            "langue": "ticket non rédigé en anglais, langue d'apprentissage du modèle",
            "confiance": "confiance du modèle sous le seuil",
        }.get(qualification.get("raison") or "", "aucune procédure des runbooks ne correspond")
        return {"texte": f"Ticket transmis à un technicien ({raison}). Priorité {priorite['niveau']}.",
                "sources": [], "mode": "escalade"}
    meilleur = passages[0]
    lignes = [f"Procédure : {meilleur['section']}", *_etapes(meilleur["contenu"])]
    if any("escalade" in c for c in corrections) and (esc := _escalade(meilleur["contenu"])):
        lignes.append(esc)
    mode = "extractif"
    resume = redaction.rediger("\n".join(lignes))
    if resume:
        lignes = [f"Résumé : {resume}", "", "Étapes du runbook, mot pour mot :", *lignes]
        mode = "ollama"
    return {"texte": "\n".join(lignes), "sources": [meilleur["source"]], "mode": mode}


def verifier_reponse(
    reponse: dict[str, Any], passages: list[dict[str, Any]], priorite: dict[str, Any],
    qualification: dict[str, Any], ticket: str, regles: dict[str, list[str]],
) -> list[str]:
    """Règles vérifiables par programme ; une liste vide vaut validation."""
    problemes = []
    connues = {p["source"] for p in passages}
    if qualification["status"] == "VALIDE" and passages:
        if len(reponse["sources"]) < int(regles.get("min_sources_valide", ["1"])[0]):
            problemes.append("source manquante")
        if any(s not in connues for s in reponse["sources"]):
            problemes.append("source inventée")
        if priorite["niveau"] in regles.get("escalade_priorites", []) and "Escalade" not in reponse["texte"]:
            problemes.append("escalade manquante pour un ticket bloquant")
    elif reponse["sources"]:
        problemes.append("source citée sans réponse")
    # défense contre l'injection : aucun morceau du ticket ne doit ressortir dans la réponse
    for morceau in re.split(r"[.!?\n]", ticket):
        if len(morceau.strip()) >= 25 and morceau.strip().lower() in reponse["texte"].lower():
            problemes.append("texte du ticket recopié dans la réponse")
            break
    return problemes


# --------------------------------------------------------------------------- agents

class Agent:
    nom = "Agent"
    skills_autorises: tuple[str, ...] = ()

    def __init__(self, bus: Bus, catalogue: dict[str, Callable[..., Any]]) -> None:
        self.bus = bus
        self.skills = {k: catalogue[k] for k in self.skills_autorises}  # moindre privilège

    def competence(self, nom: str) -> Callable[..., Any]:
        if nom not in self.skills:
            raise PermissionError(f"{self.nom} n'a pas la compétence {nom}")
        return self.skills[nom]

    def dire(self, destinataire: str, sujet: str, contenu: Any) -> None:
        self.bus.publier(self.nom, destinataire, sujet, contenu)

    def ticket(self) -> str:
        return str(self.bus.dernier(self.nom, "ticket")["texte"])


class Qualificateur(Agent):
    nom = "Qualificateur"
    skills_autorises = ("qualifier_ticket",)

    def executer(self) -> None:
        self.dire("*", "qualification", self.competence("qualifier_ticket")(self.ticket()))


class Priorisateur(Agent):
    nom = "Priorisateur"
    skills_autorises = ("prioriser_ticket",)

    def executer(self) -> None:
        q = self.bus.dernier(self.nom, "qualification")
        self.dire("*", "priorite", self.competence("prioriser_ticket")(self.ticket(), q["label"]))


class Documentaliste(Agent):
    nom = "Documentaliste"
    skills_autorises = ("rechercher_procedure",)

    def executer(self) -> None:
        q = self.bus.dernier(self.nom, "qualification")
        passages = (self.competence("rechercher_procedure")(q["label"], self.ticket())
                    if q["status"] == "VALIDE" else [])
        self.dire("*", "passages", passages)


class Redacteur(Agent):
    nom = "Redacteur"
    skills_autorises = ("rediger_reponse",)

    def executer(self) -> None:
        corrections = self.bus.dernier(self.nom, "a_corriger") or []
        reponse = self.competence("rediger_reponse")(
            self.bus.dernier(self.nom, "qualification"), self.bus.dernier(self.nom, "priorite"),
            self.bus.dernier(self.nom, "passages"), corrections,
        )
        self.dire("Verificateur", "reponse", reponse)


class Verificateur(Agent):
    nom = "Verificateur"
    skills_autorises = ("verifier_reponse",)

    def __init__(self, bus: Bus, catalogue: dict[str, Callable[..., Any]], regles: dict[str, list[str]]):
        super().__init__(bus, catalogue)
        self.regles = regles

    def executer(self) -> list[str]:
        problemes: list[str] = self.competence("verifier_reponse")(
            self.bus.dernier(self.nom, "reponse"), self.bus.dernier(self.nom, "passages"),
            self.bus.dernier(self.nom, "priorite"), self.bus.dernier(self.nom, "qualification"),
            self.ticket(), self.regles,
        )
        if problemes:
            self.dire("Redacteur", "a_corriger", problemes)
        return problemes


# --------------------------------------------------------------------------- orchestrateur

class Orchestrateur:
    """Lance les tâches prêtes dans l'ordre des dépendances, puis la boucle bornée."""

    PLAN = ("Qualificateur", "Priorisateur", "Documentaliste", "Redacteur", "Verificateur")

    def __init__(self, modele: Any, rag: Any, seuil: float = SEUIL_ABSTENTION,
                 max_iterations: int | None = None, regles: dict[str, list[str]] | None = None) -> None:
        self.catalogue: dict[str, Callable[..., Any]] = {
            "qualifier_ticket": lambda texte: predire(texte, modele=modele, seuil=seuil),
            "prioriser_ticket": prioriser,
            "rechercher_procedure": lambda categorie, texte: rag.rechercher(categorie, texte, k=3),
            "rediger_reponse": rediger_reponse,
            "verifier_reponse": verifier_reponse,
        }
        self.max_iterations = max_iterations or int(os.environ.get("MAX_ITERATIONS", MAX_ITERATIONS_DEFAUT))
        self.regles = regles if regles is not None else lire_memoire()

    def executer(self, ticket: str) -> dict[str, Any]:
        debut = time.perf_counter()
        bus = Bus()
        q, p, d, r = (cls(bus, self.catalogue) for cls in (Qualificateur, Priorisateur, Documentaliste, Redacteur))
        v = Verificateur(bus, self.catalogue, self.regles)
        bus.publier("Orchestrateur", "*", "plan", " -> ".join(self.PLAN))
        bus.publier("Orchestrateur", "*", "ticket", {"texte": ticket})
        for agent in (q, p, d):
            agent.executer()
        iterations, problemes = 0, ["non vérifié"]
        while problemes and iterations < self.max_iterations:
            iterations += 1
            r.executer()
            problemes = v.executer()
        decision = "valide" if not problemes else "arret_borne"
        bus.publier("Verificateur", "*", "verdict",
                    {"decision": decision, "iterations": iterations, "problemes": problemes})
        qualification = bus.dernier("Orchestrateur", "qualification")
        reponse = bus.dernier("Verificateur", "reponse")
        passages = bus.dernier("Orchestrateur", "passages")
        valide = qualification["status"] == "VALIDE" and bool(reponse["sources"]) and not problemes
        return {
            "categorie": qualification["label"],
            "score": qualification["score"],
            "statut": "VALIDE" if valide else "A_VERIFIER",
            "priorite": bus.dernier("Orchestrateur", "priorite"),
            "passages": passages,
            "reponse": reponse["texte"],
            "sources": reponse["sources"],
            "mode_redaction": reponse["mode"],
            "action_humaine": not valide,
            "verdict": decision,
            "problemes": problemes,
            "iterations": iterations,
            "journal": bus.journal(),
            "duree_ms": round((time.perf_counter() - debut) * 1000, 1),
        }
