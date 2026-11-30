"""Copie dans le paquet ce que la roue doit embarquer : le modèle et les runbooks.

Vérifie aussi que l'interface web est construite (incidents_app/web, par npm).

Usage, à la racine du dépôt, avant « python -m build » :
    npm --prefix web ci ; npm --prefix web run build
    python scripts/preparer_roue.py

Les deux copies sont hors Git (.gitignore) : les originaux restent models/ et data/runbooks/.
"""
import shutil
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
MODELE = RACINE / "models" / "incidents.joblib"
RUNBOOKS = RACINE / "data" / "runbooks"
PAQUET = RACINE / "incidents_app"


def main() -> int:
    if not MODELE.exists():
        print("models/incidents.joblib absent : lancez d'abord python src/train.py", file=sys.stderr)
        return 1
    if not (PAQUET / "web" / "index.html").exists():
        print("interface web absente : npm --prefix web ci puis npm --prefix web run build", file=sys.stderr)
        return 1
    (PAQUET / "models").mkdir(exist_ok=True)
    shutil.copy2(MODELE, PAQUET / "models" / MODELE.name)
    cible = PAQUET / "runbooks"
    shutil.rmtree(cible, ignore_errors=True)  # un runbook supprimé ne doit pas survivre dans la roue
    cible.mkdir()
    copies = [shutil.copy2(f, cible / f.name) for f in sorted(RUNBOOKS.glob("*.md")) if f.stem.lower() != "readme"]
    print(f"modèle copié ; {len(copies)} runbooks copiés dans incidents_app/runbooks/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
