"""Diagnostic de l'environnement : python scripts/check_setup.py (code 1 si un point bloque)."""

import importlib.util
import os
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
CATEGORIES = ["Access", "Administrative rights", "HR Support", "Hardware",
              "Internal Project", "Miscellaneous", "Purchase", "Storage"]


def main() -> int:
    erreurs: list[str] = []
    if sys.prefix == sys.base_prefix:
        print("attention : aucun environnement virtuel actif")
    for module in ["sklearn", "fastapi", "chromadb", "sentence_transformers", "click"]:
        if importlib.util.find_spec(module) is None:
            erreurs.append(f"module manquant : {module} (pip install -r requirements.txt)")
    manquants = [c for c in CATEGORIES if not (RACINE / "data" / "runbooks" / f"{c}.md").exists()]
    if manquants:
        erreurs.append(f"runbooks manquants : {', '.join(manquants)}")
    modele = Path(os.environ.get("INCIDENTS_MODELE", RACINE / "models" / "incidents.joblib"))
    if not modele.exists():
        print(f"attention : modèle absent ({modele}) : python src/train.py --csv ...")
    if not (RACINE / ".env").exists() and not os.environ.get("API_KEYS"):
        print("attention : ni .env ni API_KEYS : /predict et /resolve répondront 401")
    for erreur in erreurs:
        print(f"ERREUR : {erreur}")
    print("Environnement prêt." if not erreurs else f"{len(erreurs)} erreur(s).")
    return 1 if erreurs else 0


if __name__ == "__main__":
    raise SystemExit(main())
