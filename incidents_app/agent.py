"""Point d'entrée de la résolution : façade de l'équipe d'agents (incidents_app/equipe.py).

    python -m incidents_app.agent "my account is locked after failed login attempts"
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from incidents_app.equipe import Orchestrateur
from incidents_app.predict import SEUIL_ABSTENTION, charger_modele, predire
from incidents_app.rag import MiniRAG

STATUT_VALIDE = "VALIDE"
STATUT_A_VERIFIER = "A_VERIFIER"


class IncidentAgent:
    """Qualifie (ML), priorise (règles), documente (RAG), rédige et vérifie (agents)."""

    def __init__(
        self,
        rag: MiniRAG | None = None,
        seuil_confiance: float = SEUIL_ABSTENTION,
        modele_path: Path | None = None,
        max_iterations: int | None = None,
    ) -> None:
        self.rag = rag if rag is not None else MiniRAG()
        self.seuil_confiance = seuil_confiance
        self.modele_path = modele_path
        self.max_iterations = max_iterations
        self._modele: Any = None

    def _charger_modele(self) -> Any:
        if self._modele is None:
            self._modele = charger_modele(chemin=self.modele_path)
        return self._modele

    def qualifier(self, texte: str) -> dict[str, Any]:
        r = predire(texte, modele=self._charger_modele(), seuil=self.seuil_confiance)
        return {"categorie": r["label"], "score": r["score"], "statut": r["status"]}

    def resoudre(self, texte_ticket: str) -> dict[str, Any]:
        """Mission complète ; renvoie la réponse, ses sources citées et le journal du bus."""
        self.rag.charger_ou_indexer()
        mission = Orchestrateur(
            self._charger_modele(), self.rag, self.seuil_confiance, self.max_iterations
        ).executer(texte_ticket)
        passages = {p["source"]: p for p in mission["passages"]}
        sources = [
            {"source": s, "chemin": passages[s]["chemin"], "titre": passages[s]["section"],
             "score": passages[s]["score"]}
            for s in mission["sources"]
        ]
        humain = None
        if mission["action_humaine"]:
            humain = mission["reponse"] if not mission["sources"] else (
                f"Réponse non validée ({'; '.join(mission['problemes'])}). "
                f"Priorité {mission['priorite']['niveau']}.")
        return {
            **mission,
            "runbook": sources[0]["titre"] if sources else None,
            "resolution": mission["reponse"],
            "sources": sources,
            "message_humain": humain,
        }


def main() -> int:
    import argparse
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("texte", help="description de l'incident")
    args = parser.parse_args()
    print(json.dumps(IncidentAgent().resoudre(args.texte), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
