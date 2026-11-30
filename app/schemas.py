"""Contrats d'entrée et de sortie de l'API (Pydantic v2) : refuser avant le code métier."""
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field, StringConstraints, field_validator

CATEGORIES = Literal["Access", "Administrative rights", "HR Support", "Hardware",
                     "Internal Project", "Miscellaneous", "Purchase", "Storage"]
Texte = Annotated[str, StringConstraints(min_length=1, max_length=2000)]
LOT_MAX = 500


class _AvecTexte(BaseModel):
    text: Texte = Field(..., description="Description de l'incident (anglais conseillé)",
                        examples=["My account is locked after failed login attempts"])

    @field_validator("text")
    @classmethod
    def refuser_texte_blanc(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("texte vide une fois les blancs retirés")
        return v


class PredictRequest(_AvecTexte):
    pass


class ResolveRequest(_AvecTexte):
    pass


class ExplainRequest(_AvecTexte):
    pass


class SearchRequest(_AvecTexte):
    categorie: CATEGORIES | None = Field(None, description="Filtre facultatif sur une catégorie")


class LotRequest(BaseModel):
    textes: list[Texte] = Field(..., min_length=1, max_length=LOT_MAX)


class FeedbackRequest(_AvecTexte):
    categorie_predite: str = Field(..., max_length=40)
    categorie_corrigee: CATEGORIES
    commentaire: str = Field("", max_length=500)


class PredictResponse(BaseModel):
    label: str = Field(..., description="Catégorie, ou INDETERMINE sous le seuil")
    score: float = Field(..., ge=0, le=1)
    text: str
    status: Literal["VALIDE", "A_VERIFIER"]
    raison: Literal["confiance", "langue"] | None = Field(None, description="Pourquoi un humain doit vérifier")


class LotResponse(BaseModel):
    resultats: list[dict[str, Any]]
    resume: dict[str, int]


class HealthResponse(BaseModel):
    status: str
    model: str


class InfoResponse(BaseModel):
    version: str
    modele: str
    seuil_abstention: float
    seuil_rag: float
    classes: list[str]
    metriques: dict[str, Any]
    redaction: str


class ExplainResponse(BaseModel):
    categorie: str
    base: float
    marge: float
    contributions: list[dict[str, Any]]
    part_bigrammes: float
    termes_connus: int
    ecart_additivite: float


class Passage(BaseModel):
    categorie: str | None
    section: str | None
    source: str | None
    contenu: str
    score: float
    dense: float
    lexical: float


class SearchResponse(BaseModel):
    passages: list[Passage]
    trouve: bool


class ResolveResponse(BaseModel):
    categorie: str
    score: float = Field(..., ge=0, le=1)
    statut: Literal["VALIDE", "A_VERIFIER"]
    priorite: dict[str, Any]
    runbook: str | None
    resolution: str
    sources: list[dict[str, Any]]
    passages: list[dict[str, Any]]
    action_humaine: bool
    message_humain: str | None
    verdict: str
    problemes: list[str]
    iterations: int
    mode_redaction: str
    journal: list[dict[str, str]]
    duree_ms: float


class DriftResponse(BaseModel):
    lot: dict[str, float]
    reference: dict[str, float]
    ecarts: dict[str, float]
    alerte: bool
    lot_suffisant: bool


class StatsResponse(BaseModel):
    requetes: int
    par_route: dict[str, int]
    taux_4xx: float
    taux_5xx: float
    latence_p95_ms: float
    abstentions: int
    predictions: int
    retours: int


# ------------------------------------------------------------------ comptes (app/comptes.py)
class JetonResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"]
    expires_in: int = Field(..., description="Durée de validité du jeton, en secondes")
    identifiant: str
    role: Literal["user", "admin"]


class UtilisateurResponse(BaseModel):
    identifiant: str
    role: Literal["user", "admin"]
    actif: bool
    cree_le: str
    modifie_le: str


class UtilisateurCreation(BaseModel):
    identifiant: str = Field(..., min_length=3, max_length=32, examples=["technicien.dupont"])
    mot_de_passe: str = Field(..., min_length=12, max_length=128)
    role: Literal["user", "admin"] = "user"


class UtilisateurModification(BaseModel):
    role: Literal["user", "admin"] | None = None
    actif: bool | None = None
    mot_de_passe: str | None = Field(None, min_length=12, max_length=128,
                                     description="Nouveau mot de passe fixé par l'administrateur")


class MotDePasseRequest(BaseModel):
    ancien: str = Field(..., max_length=128)
    nouveau: str = Field(..., min_length=12, max_length=128)
