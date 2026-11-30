"""Authentification et autorisation par rôle.

Deux façons de s'authentifier, vérifiées dans cet ordre :
    1. un jeton « Authorization: Bearer » obtenu par POST /v1/auth/token (comptes des personnes,
       rôles user et admin, voir app/comptes.py) : c'est ce qu'utilise l'interface web ;
    2. une clé « X-API-Key » (TP 2) pour les scripts et les autres services. Les clés ne sont jamais
       dans le code : variable API_KEYS, format « cle:role,cle:role », lue dans .env (ignoré par Git).
Droits : un compte « user » a les droits d'une clé « client » ; « admin » a tous les droits.

    authentification : qui appelle ?          -> 401 si la clé manque ou est inconnue
    autorisation     : a-t-il le droit de ... ? -> 403 si son rôle ne suffit pas
"""
import os
import secrets
from collections.abc import Callable
from typing import Annotated, Literal

from fastapi import Depends, HTTPException, Request, Security
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer

from app import comptes

Role = Literal["client", "admin"]
ROLES: tuple[Role, ...] = ("client", "admin")
LONGUEUR_MIN = 16  # une clé courte se devine : on refuse de démarrer avec

EN_TETE = APIKeyHeader(name="X-API-Key", auto_error=False,
                       description="Clé d'API ; le rôle associé décide des routes accessibles")
BEARER = HTTPBearer(auto_error=False, description="Jeton obtenu par POST /v1/auth/token")
NON_AUTHENTIFIE = {"WWW-Authenticate": "Bearer, APIKey"}


def charger_cles(brut: str | None = None) -> dict[str, Role]:
    """Lit API_KEYS. Sans clé configurée, personne n'entre : on ferme par défaut."""
    brut = os.environ.get("API_KEYS", "") if brut is None else brut
    cles: dict[str, Role] = {}
    for entree in filter(None, (morceau.strip() for morceau in brut.split(","))):
        cle, _, role = entree.rpartition(":")
        if role not in ROLES:
            raise ValueError(f"rôle inconnu dans API_KEYS : {role!r} (attendu : client ou admin)")
        if len(cle) < LONGUEUR_MIN:
            # on ne recopie jamais la clé dans un message d'erreur : il finirait dans les journaux
            raise ValueError(f"clé trop courte dans API_KEYS ({len(cle)} caractères, minimum {LONGUEUR_MIN})")
        cles[cle] = role
    return cles


def identifier(request: Request, cle: Annotated[str | None, Security(EN_TETE)],
               jeton: Annotated[HTTPAuthorizationCredentials | None, Security(BEARER)]) -> Role:
    """Authentification : renvoie le niveau de droits de l'appelant, ou lève une 401.

    L'identité (« compte:<identifiant> » ou « cle-api ») est gardée dans request.state.qui pour
    le journal d'audit et les routes qui en ont besoin.
    """
    if jeton:
        try:
            compte = comptes.lire_jeton(jeton.credentials)
        except comptes.AuthentificationRefusee as e:
            raise HTTPException(401, str(e), headers=NON_AUTHENTIFIE) from None
        except RuntimeError:
            raise HTTPException(503, "Authentification par compte non configurée (JWT_SECRET)") from None
        request.state.qui = f"compte:{compte['identifiant']}"
        return "admin" if compte["role"] == "admin" else "client"
    if not cle:
        raise HTTPException(401, "Authentification requise : jeton Bearer ou en-tête X-API-Key",
                            headers=NON_AUTHENTIFIE)
    for connue, role in charger_cles().items():
        # compare_digest prend le même temps que la clé soit juste ou fausse
        if secrets.compare_digest(cle.encode(), connue.encode()):
            request.state.qui = "cle-api"
            return role
    raise HTTPException(401, "Clé d'API invalide", headers=NON_AUTHENTIFIE)


def exiger(*autorises: Role) -> Callable[[Role], Role]:
    """Autorisation : fabrique une dépendance qui n'accepte que les rôles donnés."""

    def verifier(role: Annotated[Role, Depends(identifier)]) -> Role:
        if role not in autorises:
            raise HTTPException(403, f"Accès refusé au rôle « {role} »")
        return role

    return verifier
