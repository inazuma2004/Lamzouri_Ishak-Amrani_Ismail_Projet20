"""Comptes des techniciens : rôles user et admin, mots de passe Argon2id, jetons JWT courts.

Format retenu, celui que recommandent FastAPI et l'OWASP :
    POST /v1/auth/token (OAuth2, flux « password ») -> jeton JWT signé HS256, envoyé ensuite dans
    l'en-tête « Authorization: Bearer <jeton> » (RFC 6750) ; durée 30 min par défaut.
    Mots de passe hachés en Argon2id (OWASP Password Storage, premier choix), jamais stockés en clair.
    Cinq échecs pour un identifiant le bloquent 15 minutes ; le message d'échec ne dit pas si
    l'identifiant existe, et un identifiant inconnu coûte le même calcul qu'un mot de passe faux.
Les clés X-API-Key (app/securite.py) restent pour les scripts et les autres services.
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

RoleCompte = Literal["user", "admin"]
ROLES_COMPTE: tuple[RoleCompte, ...] = ("user", "admin")
ALGORITHME = "HS256"
LONGUEUR_MIN_MDP = 12      # NIST SP 800-63B : au moins 8 ; 12 pour un outil interne exposé
LONGUEUR_MAX_MDP = 128     # au-delà, un hachage coûteux devient un moyen de saturer le serveur
LONGUEUR_MIN_SECRET = 32
ESSAIS_MAX = 5
BLOCAGE_S = 15 * 60
FORMAT_IDENTIFIANT = re.compile(r"^[a-z0-9][a-z0-9._-]{2,31}$")

_HACHEUR = PasswordHasher()  # Argon2id, paramètres par défaut d'argon2-cffi (profil RFC 9106)
_HACHE_FACTICE = _HACHEUR.hash("identifiant-inconnu-meme-cout")
_verrou = threading.Lock()
_echecs: dict[str, tuple[int, float]] = {}  # identifiant -> (échecs, bloqué jusqu'à)


class AuthentificationRefusee(Exception):
    """Identifiant ou mot de passe faux, ou compte désactivé : un seul message pour tous."""


class CompteBloque(Exception):
    def __init__(self, secondes: int) -> None:
        super().__init__(f"Trop d'échecs : réessayez dans {secondes // 60 + 1} min")
        self.secondes = secondes


def chemin() -> Path:
    return Path(os.environ.get("INCIDENTS_UTILISATEURS",
                               Path.home() / ".incidents-app" / "utilisateurs.json"))


def duree_jeton_s() -> int:
    return int(os.environ.get("JETON_DUREE_MINUTES", "30")) * 60


def secret() -> str:
    valeur = os.environ.get("JWT_SECRET", "")
    if len(valeur) < LONGUEUR_MIN_SECRET:
        raise RuntimeError(f"JWT_SECRET absent ou de moins de {LONGUEUR_MIN_SECRET} caractères (.env)")
    return valeur


# ------------------------------------------------------------------ stockage
def _lire() -> dict[str, dict[str, Any]]:
    fichier = chemin()
    if not fichier.exists():
        return {}
    return dict(json.loads(fichier.read_text(encoding="utf-8")).get("utilisateurs", {}))


def _ecrire(comptes: dict[str, dict[str, Any]]) -> None:
    fichier = chemin()
    fichier.parent.mkdir(parents=True, exist_ok=True)
    provisoire = fichier.with_suffix(".tmp")
    provisoire.write_text(json.dumps({"utilisateurs": comptes}, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(provisoire, fichier)  # remplacement atomique : jamais de fichier à moitié écrit


def _maintenant() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _public(identifiant: str, c: dict[str, Any]) -> dict[str, Any]:
    return {"identifiant": identifiant, "role": c["role"], "actif": c["actif"],
            "cree_le": c["cree_le"], "modifie_le": c["modifie_le"]}


# ------------------------------------------------------------------ règles
def normaliser(identifiant: str) -> str:
    ident = identifiant.strip().lower()
    if not FORMAT_IDENTIFIANT.match(ident):
        raise ValueError("identifiant : 3 à 32 caractères, lettres minuscules, chiffres, « . », « _ » ou « - »")
    return ident


def verifier_mot_de_passe(mot_de_passe: str, identifiant: str) -> None:
    if not LONGUEUR_MIN_MDP <= len(mot_de_passe) <= LONGUEUR_MAX_MDP:
        raise ValueError(f"mot de passe : {LONGUEUR_MIN_MDP} à {LONGUEUR_MAX_MDP} caractères")
    if identifiant in mot_de_passe.lower():
        raise ValueError("mot de passe : il ne doit pas contenir l'identifiant")
    if len(set(mot_de_passe)) < 6:
        raise ValueError("mot de passe : trop répétitif (au moins 6 caractères différents)")


# ------------------------------------------------------------------ gestion des comptes
def lister() -> list[dict[str, Any]]:
    return [_public(i, c) for i, c in sorted(_lire().items())]


def creer(identifiant: str, mot_de_passe: str, role: RoleCompte) -> dict[str, Any]:
    ident = normaliser(identifiant)
    if role not in ROLES_COMPTE:
        raise ValueError("rôle : user ou admin")
    verifier_mot_de_passe(mot_de_passe, ident)
    with _verrou:
        comptes = _lire()
        if ident in comptes:
            raise ValueError(f"le compte « {ident} » existe déjà")
        comptes[ident] = {"role": role, "hachage": _HACHEUR.hash(mot_de_passe), "actif": True,
                          "version": 1, "cree_le": _maintenant(), "modifie_le": _maintenant()}
        _ecrire(comptes)
    return _public(ident, comptes[ident])


def modifier(identifiant: str, *, role: RoleCompte | None = None, actif: bool | None = None,
             mot_de_passe: str | None = None) -> dict[str, Any]:
    """Toute modification incrémente la version : les jetons déjà émis deviennent invalides."""
    ident = normaliser(identifiant)
    with _verrou:
        comptes = _lire()
        if ident not in comptes:
            raise KeyError(ident)
        c = comptes[ident]
        if role is not None:
            if role not in ROLES_COMPTE:
                raise ValueError("rôle : user ou admin")
            c["role"] = role
        if actif is not None:
            c["actif"] = actif
        if mot_de_passe is not None:
            verifier_mot_de_passe(mot_de_passe, ident)
            c["hachage"] = _HACHEUR.hash(mot_de_passe)
        admins_actifs = [i for i, x in comptes.items() if x["role"] == "admin" and x["actif"]]
        if not admins_actifs:
            raise ValueError("il doit rester au moins un administrateur actif")
        c["version"] += 1
        c["modifie_le"] = _maintenant()
        _ecrire(comptes)
    with _verrou:
        _echecs.pop(ident, None)  # un administrateur qui réinitialise débloque aussi le compte
    return _public(ident, c)


# ------------------------------------------------------------------ connexion et jetons
def authentifier(identifiant: str, mot_de_passe: str) -> dict[str, Any]:
    ident = identifiant.strip().lower()
    with _verrou:
        echecs, jusqua = _echecs.get(ident, (0, 0.0))
    if jusqua > time.time():
        raise CompteBloque(int(jusqua - time.time()))
    compte = _lire().get(ident)
    try:
        _HACHEUR.verify(compte["hachage"] if compte else _HACHE_FACTICE, mot_de_passe[:LONGUEUR_MAX_MDP])
        valide = compte is not None and compte["actif"]
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        valide = False
    if not valide:
        with _verrou:
            echecs += 1
            _echecs[ident] = (0, time.time() + BLOCAGE_S) if echecs >= ESSAIS_MAX else (echecs, 0.0)
        raise AuthentificationRefusee("Identifiant ou mot de passe incorrect")
    with _verrou:
        _echecs.pop(ident, None)
    assert compte is not None
    return _public(ident, compte) | {"version": compte["version"]}


def emettre_jeton(compte: dict[str, Any]) -> tuple[str, int]:
    duree = duree_jeton_s()
    maintenant = int(time.time())
    charge = {"sub": compte["identifiant"], "role": compte["role"], "ver": compte["version"],
              "iat": maintenant, "exp": maintenant + duree, "iss": "incidents-app"}
    return jwt.encode(charge, secret(), algorithm=ALGORITHME), duree


def lire_jeton(jeton: str) -> dict[str, Any]:
    """Vérifie signature, expiration, émetteur, puis que le compte est toujours actif et inchangé."""
    try:
        charge = jwt.decode(jeton, secret(), algorithms=[ALGORITHME], issuer="incidents-app",
                            options={"require": ["exp", "iat", "sub", "iss"]})
    except jwt.ExpiredSignatureError:
        raise AuthentificationRefusee("Session expirée : reconnectez-vous") from None
    except jwt.InvalidTokenError:
        raise AuthentificationRefusee("Jeton invalide") from None
    compte = _lire().get(charge["sub"])
    if not compte or not compte["actif"] or compte["version"] != charge.get("ver"):
        raise AuthentificationRefusee("Session révoquée : reconnectez-vous")
    return {"identifiant": charge["sub"], "role": compte["role"], "expire": charge["exp"]}
