"""Mini-RAG extractif sur les runbooks IT (semaine 9).

- Découpage par section Markdown (``##``) : chaque passage sait d'où il vient,
  et la citation est « document > section », un endroit qu'un humain peut ouvrir.
- Recherche hybride : 0,7 × similarité dense (sentence-transformers, ChromaDB)
  + 0,3 × part des mots utiles de la requête présents dans le passage.
  Le dense capte les reformulations, le lexical les correspondances littérales.
- Sous SEUIL_RAG, aucun passage n'est rendu : mieux vaut « je ne sais pas »
  qu'une source citée à tort.
- Aucun modèle génératif : le passage est rendu mot pour mot (voir redaction.py
  pour la mise en forme facultative par un modèle local).

Le dossier des runbooks se surcharge par ``INCIDENTS_RUNBOOKS``.

    python -m incidents_app.rag --indexer
    python -m incidents_app.rag --rechercher Hardware "screen flickering"
"""

from __future__ import annotations

import hashlib
import logging
import os
import re
from pathlib import Path
from typing import Any

import chromadb
import chromadb.errors
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)

EMBEDDING_MODEL = "all-MiniLM-L6-v2"
DEFAULT_PERSIST_DIR = "chroma_db"
DEFAULT_COLLECTION = "runbooks_it"
DEFAULT_RUNBOOKS_DIR = "data/runbooks"
ENV_RUNBOOKS = "INCIDENTS_RUNBOOKS"
ENV_INDEX = "INCIDENTS_INDEX"
# Copie embarquée dans la roue (scripts/preparer_roue.py) : un paquet installé hors du dépôt
# n'a ni data/runbooks ni droit d'écrire dans son dossier d'installation.
PAQUET_RUNBOOKS = Path(__file__).resolve().parent / "runbooks"
INDEX_UTILISATEUR = Path.home() / ".incidents-app" / "chroma_db"

ALPHA = 0.7  # poids du dense ; 1.0 = recherche purement sémantique
SEUIL_RAG = 0.27  # milieu de l'écart mesuré : bonnes >= 0,40, hors corpus <= 0,15 (docs/evaluation.md)
LONGUEUR_MIN = 40  # une section plus courte ne répond à rien et encombre l'index
VERSION_INDEX = "mots-cles-en-v1"  # à changer quand la façon d'encoder change

MOTS_VIDES = {
    "the", "and", "for", "with", "from", "that", "this", "have", "has", "are", "was", "were",
    "not", "but", "can", "cannot", "could", "please", "thanks", "thank", "hello", "dear",
    "regards", "you", "your", "our", "any", "all", "also", "into", "about", "after", "before",
    "when", "les", "des", "une", "pour", "avec", "dans", "sur", "pas", "est", "sont", "que",
    "qui", "par", "mon", "mes", "ses", "aux", "hi", "re", "fw", "fwd",
}


def _dans_le_depot() -> bool:
    return Path(DEFAULT_RUNBOOKS_DIR).is_dir()


def _dossier_runbooks(dossier: str | None = None) -> str:
    """Argument > variable d'environnement > data/runbooks du dépôt > copie embarquée."""
    choisi = dossier or os.environ.get(ENV_RUNBOOKS)
    if choisi:
        return choisi
    return DEFAULT_RUNBOOKS_DIR if _dans_le_depot() else str(PAQUET_RUNBOOKS)


def _dossier_index() -> str:
    """Variable d'environnement > chroma_db/ du dépôt > dossier de l'utilisateur."""
    choisi = os.environ.get(ENV_INDEX)
    if choisi:
        return choisi
    return DEFAULT_PERSIST_DIR if _dans_le_depot() else str(INDEX_UTILISATEUR)


def mots_utiles(texte: str) -> set[str]:
    return {m for m in re.findall(r"[a-zà-ÿ0-9]+", texte.lower()) if len(m) > 2 and m not in MOTS_VIDES}


def score_lexical(requete: str, passage: str) -> float:
    """Part des mots utiles de la requête présents dans le passage (0 à 1)."""
    mots = mots_utiles(requete)
    return len(mots & mots_utiles(passage)) / len(mots) if mots else 0.0


def _texte_recherche(contenu: str) -> str:
    """Ce qui est comparé à la requête : la ligne de mots-clés anglais, sinon tout le passage."""
    for ligne in contenu.splitlines():
        if ligne.startswith("Mots-clés"):
            return ligne.partition(":")[2].strip()
    return contenu


def decouper(fichier: Path) -> list[dict[str, Any]]:
    """Découpe un runbook en passages, un par section ``##``."""
    texte = fichier.read_text(encoding="utf-8")
    passages = []
    for bloc in re.split(r"^## ", texte, flags=re.MULTILINE)[1:]:
        titre, _, corps = bloc.partition("\n")
        corps = corps.strip()
        if len(corps) < LONGUEUR_MIN:
            continue
        passages.append({
            "id": f"{fichier.stem}::{titre.strip()}",
            "categorie": fichier.stem,
            "section": titre.strip(),
            "source": f"{fichier.name} > {titre.strip()}",
            "chemin": str(fichier),
            "contenu": corps,
        })
    return passages


class MiniRAG:
    """Index vectoriel des passages de runbooks, avec recherche hybride et refus."""

    def __init__(
        self,
        persist_directory: str | None = None,
        collection_name: str = DEFAULT_COLLECTION,
        embedding_model: str = EMBEDDING_MODEL,
        alpha: float = ALPHA,
        seuil: float = SEUIL_RAG,
    ) -> None:
        self.persist_directory = persist_directory or _dossier_index()
        self.collection_name = collection_name
        self.embedding_model_name = embedding_model
        self.alpha = alpha
        self.seuil = seuil
        self._model: SentenceTransformer | None = None
        self._client: Any = None  # chromadb n'a pas de stubs de typage
        self._collection: Any = None

    @property
    def model(self) -> SentenceTransformer:
        if self._model is None:
            self._model = SentenceTransformer(self.embedding_model_name)
        return self._model

    @property
    def client(self) -> Any:
        if self._client is None:
            Path(self.persist_directory).mkdir(parents=True, exist_ok=True)
            self._client = chromadb.PersistentClient(path=self.persist_directory)
        return self._client

    @property
    def collection(self) -> Any:
        if self._collection is None:
            self._collection = self.client.get_or_create_collection(
                name=self.collection_name, metadata={"hnsw:space": "cosine"}
            )
        return self._collection

    def _passages(self, runbooks_dir: str | None = None) -> list[dict[str, Any]]:
        dossier = Path(_dossier_runbooks(runbooks_dir))
        if not dossier.exists():
            return []
        return [
            p for f in sorted(dossier.glob("*.md")) if f.stem.lower() != "readme" for p in decouper(f)
        ]

    @staticmethod
    def _empreinte(passages: list[dict[str, Any]]) -> str:
        texte = VERSION_INDEX + "".join(p["id"] + p["contenu"] for p in passages)
        return hashlib.sha256(texte.encode()).hexdigest()[:16]

    def indexer_runbooks(self, runbooks_dir: str | None = None) -> dict[str, int]:
        """Reconstruit l'index ; renvoie le nombre de passages par catégorie."""
        passages = self._passages(runbooks_dir)
        if not passages:
            return {}
        try:
            self.client.delete_collection(name=self.collection_name)
        except (ValueError, chromadb.errors.NotFoundError):
            logger.debug("Collection %s absente : premier index", self.collection_name)
        self._collection = self.client.create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine", "empreinte": self._empreinte(passages)},
        )
        self.collection.add(
            ids=[p["id"] for p in passages],
            documents=[p["contenu"] for p in passages],
            metadatas=[{k: p[k] for k in ("categorie", "section", "source", "chemin")} for p in passages],
            # tickets et encodeur sont anglais, les procédures françaises : on encode les mots-clés
            embeddings=self.model.encode(
                [_texte_recherche(p["contenu"]) for p in passages], convert_to_numpy=True
            ).tolist(),
        )
        compte: dict[str, int] = {}
        for p in passages:
            compte[p["categorie"]] = compte.get(p["categorie"], 0) + 1
        return compte

    def rechercher(
        self, categorie: str | None, requete: str, k: int = 3, seuil: float | None = None
    ) -> list[dict[str, Any]]:
        """Les k meilleurs passages au-dessus du seuil, filtrés par catégorie si elle est donnée.

        Chaque résultat : categorie, section, source, chemin, contenu, score, dense, lexical.
        Une liste vide veut dire « pas de réponse dans les runbooks ».
        """
        try:
            return self._rechercher(categorie, requete, k, seuil)
        except chromadb.errors.NotFoundError:
            # un autre processus (incidents index, un second worker) a reconstruit l'index :
            # on relit la nouvelle collection au lieu de répondre 500
            self._collection = None
            return self._rechercher(categorie, requete, k, seuil)

    def _rechercher(self, categorie: str | None, requete: str, k: int, seuil: float | None) -> list[dict[str, Any]]:
        total = self.compter()
        if total == 0:
            return []
        seuil = self.seuil if seuil is None else seuil
        vecteur = self.model.encode([requete], convert_to_numpy=True).tolist()[0]
        reponse = self.collection.query(
            query_embeddings=[vecteur],
            n_results=total,  # quelques dizaines de passages : on les rescore tous
            where={"categorie": categorie} if categorie else None,
            include=["documents", "metadatas", "distances"],
        )
        resultats = []
        for doc, meta, dist in zip(
            (reponse.get("documents") or [[]])[0],
            (reponse.get("metadatas") or [[]])[0],
            (reponse.get("distances") or [[]])[0],
        ):
            dense = max(0.0, 1.0 - float(dist))
            lexical = score_lexical(requete, _texte_recherche(doc))
            score = self.alpha * dense + (1 - self.alpha) * lexical
            resultats.append({
                "categorie": meta.get("categorie"),
                "section": meta.get("section"),
                "titre": meta.get("section"),
                "source": meta.get("source"),
                "chemin": meta.get("chemin", ""),
                "contenu": doc,
                "score": round(score, 4),
                "dense": round(dense, 4),
                "lexical": round(lexical, 4),
            })
        resultats.sort(key=lambda r: r["score"], reverse=True)
        return [r for r in resultats if r["score"] >= seuil][:k]

    def compter(self) -> int:
        if self._collection is None:
            try:
                return int(self.client.get_collection(self.collection_name).count())
            except Exception:  # noqa: BLE001 - collection absente ou base neuve
                return 0
        return int(self._collection.count())

    def charger_ou_indexer(self, runbooks_dir: str | None = None) -> MiniRAG:
        """Réutilise l'index s'il correspond aux runbooks actuels, sinon le reconstruit."""
        attendue = self._empreinte(self._passages(runbooks_dir))
        try:
            existante = (self.client.get_collection(self.collection_name).metadata or {}).get("empreinte")
        except Exception:  # noqa: BLE001 - collection absente
            existante = None
        if existante != attendue:
            self.indexer_runbooks(runbooks_dir)
        return self


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--indexer", action="store_true", help="reconstruit l'index")
    parser.add_argument("--rechercher", nargs=2, metavar=("CATEGORIE", "REQUETE"))
    parser.add_argument("--runbooks-dir", default=None)
    args = parser.parse_args()
    rag = MiniRAG()
    if args.indexer:
        compte = rag.indexer_runbooks(args.runbooks_dir)
        print(f"{sum(compte.values())} passages indexés : {compte}")
        return 0
    if args.rechercher:
        categorie, requete = args.rechercher
        resultats = rag.charger_ou_indexer(args.runbooks_dir).rechercher(categorie, requete)
        if not resultats:
            print("Aucun passage au-dessus du seuil : pas de réponse dans les runbooks.")
            return 1
        for r in resultats:
            print(f"[{r['score']:.3f}] {r['source']}  (dense {r['dense']}, lexical {r['lexical']})")
        return 0
    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
