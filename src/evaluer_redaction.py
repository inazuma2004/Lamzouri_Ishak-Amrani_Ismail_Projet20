"""Évalue la rédaction facultative par Ollama sur les 27 sections des runbooks.

Usage : LLM_BACKEND=ollama python src/evaluer_redaction.py
Pour chaque section : latence, et fidélité mesurée sans juge humain :
- termes techniques ajoutés : nombres, commandes entre `...` et mots en MAJUSCULES absents de la section ;
- mots de contenu ajoutés : part des mots de 6 lettres ou plus du résumé absents de la section.
Écrit models/evaluation_redaction.json et affiche les résumés pour relecture.
"""
from __future__ import annotations

import json
import os
import re
import statistics
import sys
import time
import unicodedata
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from incidents_app import redaction
from incidents_app.equipe import _etapes
from incidents_app.rag import decouper

SORTIE = RACINE / "models" / "evaluation_redaction.json"


def _norme(mot: str) -> str:
    return unicodedata.normalize("NFKD", mot.lower()).encode("ascii", "ignore").decode()


def termes_techniques(texte: str) -> set[str]:
    return set(re.findall(r"`[^`]+`|\b\d+\b|\b[A-Z]{2,}\b", texte))


def mots_contenu(texte: str) -> set[str]:
    return {_norme(m) for m in re.findall(r"[^\W\d_]{6,}", texte)}


def evaluer() -> dict:
    if redaction.backend() != "ollama":
        raise SystemExit("LLM_BACKEND=ollama requis")
    resultats = []
    for fichier in sorted((RACINE / "data" / "runbooks").glob("*.md")):
        if fichier.name == "README.md":
            continue
        for p in decouper(fichier):
            procedure = "\n".join([f"Procédure : {p['section']}", *_etapes(p["contenu"])])
            debut = time.perf_counter()
            resume = redaction.rediger(procedure) or ""
            duree = time.perf_counter() - debut
            source_mots = mots_contenu(p["contenu"] + " " + p["section"])
            mots = mots_contenu(resume)
            ajoutes_tech = sorted(termes_techniques(resume) - termes_techniques(p["contenu"]))
            part = len(mots - source_mots) / len(mots) if mots else 1.0
            resultats.append({"source": p["source"], "duree_s": round(duree, 2), "resume": resume,
                              "termes_ajoutes": ajoutes_tech, "part_mots_ajoutes": round(part, 3)})
            print(f"\n=== {p['source']} ({duree:.1f} s, mots ajoutés {part:.0%}, termes ajoutés {ajoutes_tech})\n{resume}")
    durees = [r["duree_s"] for r in resultats]
    synthese = {
        "modele": os.environ.get("OLLAMA_MODELE", "llama3.2:1b"),
        "sections": len(resultats),
        "resumes_vides": sum(not r["resume"] for r in resultats),
        "latence_mediane_s": round(statistics.median(durees), 2),
        "latence_max_s": max(durees),
        "sections_avec_terme_ajoute": sum(bool(r["termes_ajoutes"]) for r in resultats),
        "part_mots_ajoutes_moyenne": round(statistics.mean(r["part_mots_ajoutes"] for r in resultats), 3),
        "details": resultats,
    }
    SORTIE.write_text(json.dumps(synthese, ensure_ascii=False, indent=2), encoding="utf-8")
    return synthese


if __name__ == "__main__":
    s = evaluer()
    print(json.dumps({k: v for k, v in s.items() if k != "details"}, ensure_ascii=False, indent=2))
