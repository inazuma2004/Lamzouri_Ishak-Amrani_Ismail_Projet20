"""API REST de l'agent de résolution d'incidents IT.

Routes publiques : /health, /info. Routes protégées par X-API-Key et limitées en débit, sous le
préfixe de version /v1 : /v1/predict, /v1/predict/lot, /v1/explain, /v1/resolve, /v1/search,
/v1/drift, /v1/feedback, /v1/stats ; /v1/index (reconstruire l'index) est réservée au rôle admin.
Comptes (app/comptes.py) : POST /v1/auth/token donne un jeton Bearer ; /v1/auth/moi,
/v1/auth/mot-de-passe ; /v1/utilisateurs (gestion des comptes) est réservée au rôle admin.
Les mêmes routes sans /v1 restent servies, marquées dépréciées, pour les clients existants.
L'interface web (React, construite dans incidents_app/web) est servie à la racine / par cette API.
Chaque requête reçoit un identifiant (en-tête X-Request-ID) ; le journal garde la route,
le statut et la durée, jamais le texte du ticket.
"""
import csv
import json
import logging
import os
import time
import uuid
from collections import Counter, deque
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Annotated, Any

import numpy as np
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, Response
from fastapi.exception_handlers import http_exception_handler, request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import comptes
from app.model import load_model
from app.schemas import (
    DriftResponse,
    ExplainRequest,
    ExplainResponse,
    FeedbackRequest,
    HealthResponse,
    InfoResponse,
    JetonResponse,
    LotRequest,
    LotResponse,
    MotDePasseRequest,
    PredictRequest,
    PredictResponse,
    ResolveRequest,
    ResolveResponse,
    SearchRequest,
    SearchResponse,
    StatsResponse,
    UtilisateurCreation,
    UtilisateurModification,
    UtilisateurResponse,
)
from app.securite import EN_TETE, exiger
from incidents_app import __version__, redaction
from incidents_app.agent import IncidentAgent
from incidents_app.derive import comparer, signaux
from incidents_app.explication import expliquer
from incidents_app.predict import SEUIL_ABSTENTION, chemin_modele
from incidents_app.rag import SEUIL_RAG, MiniRAG

load_dotenv()  # lit .env s'il existe ; ne remplace jamais une variable déjà définie
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("incident_api")

CODES = {400: "REQUETE_INVALIDE", 401: "NON_AUTHENTIFIE", 403: "ACCES_REFUSE", 404: "INTROUVABLE",
         405: "METHODE_NON_AUTORISEE", 422: "ENTREE_INVALIDE", 429: "TROP_DE_REQUETES",
         500: "ERREUR_INTERNE", 503: "MODELE_INDISPONIBLE"}
ROUTES_PROTEGEES = {"/predict", "/predict/lot", "/explain", "/resolve", "/search", "/drift",
                    "/feedback", "/stats", "/index"}
ROUTES_PROTEGEES |= {"/v1" + r for r in ROUTES_PROTEGEES}


def _au_contrat(chemin: str) -> bool:
    """Tout /v1/… répond au format d'erreur stable, y compris /v1/utilisateurs/<identifiant>."""
    return chemin.startswith("/v1/") or chemin in ROUTES_PROTEGEES


# En-têtes de sécurité (OWASP Secure Headers) ; /docs charge Swagger UI depuis un CDN, sans CSP
EN_TETES_SECURITE = {"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
                     "Referrer-Policy": "no-referrer", "Cross-Origin-Opener-Policy": "same-origin"}
CSP = ("default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; font-src 'self'; "
       "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")


class Suivi:
    """Mesures de l'API pour la supervision : 1 000 dernières requêtes, en mémoire."""

    def __init__(self) -> None:
        self.requetes: deque[tuple[str, int, float]] = deque(maxlen=1000)
        self.predictions = 0
        self.abstentions = 0
        self.retours = 0

    def resume(self) -> dict[str, Any]:
        n = len(self.requetes)
        statuts = [s for _, s, _ in self.requetes]
        return {
            "requetes": n,
            "par_route": dict(Counter(r for r, _, _ in self.requetes)),
            "taux_4xx": round(sum(400 <= s < 500 for s in statuts) / n, 4) if n else 0.0,
            "taux_5xx": round(sum(s >= 500 for s in statuts) / n, 4) if n else 0.0,
            "latence_p95_ms": round(float(np.percentile([d for _, _, d in self.requetes], 95)), 2) if n else 0.0,
            "abstentions": self.abstentions,
            "predictions": self.predictions,
            "retours": self.retours,
        }


def _erreur(statut: int, message: str, en_tetes: dict[str, str] | None = None) -> JSONResponse:
    corps = {"erreur": {"code": CODES.get(statut, f"HTTP_{statut}"), "message": message}}
    return JSONResponse(corps, status_code=statut, headers=en_tetes)


def _charger_metriques() -> dict[str, Any]:
    for chemin in (os.environ.get("INCIDENTS_METRIQUES"), chemin_modele().parent / "metrics.json",
                   Path("models/metrics.json")):
        if chemin and Path(chemin).exists():
            return dict(json.loads(Path(chemin).read_text(encoding="utf-8")))
    return {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Démarrage de l'API Incidents IT %s", __version__)
    try:
        from app.securite import charger_cles
        nb_cles = len(charger_cles())
    except ValueError as e:
        nb_cles = 0
        logger.warning("Clés d'API mal configurées (%s)", e)
    if nb_cles == 0:
        logger.warning("Aucune clé dans API_KEYS : les routes protégées répondront 401")
    app.state.classifier = load_model()  # sans modèle, l'API refuse de démarrer
    agent = IncidentAgent(rag=MiniRAG())
    agent._modele = app.state.classifier.pipeline  # un seul modèle en mémoire
    agent.rag.charger_ou_indexer()  # le premier /resolve est immédiat
    agent.rag.rechercher(None, "warm up")  # premier encodage (torch) payé au démarrage, pas par l'utilisateur
    app.state.agent = agent
    app.state.metriques = _charger_metriques()
    app.state.suivi = Suivi()
    app.state.fenetres = {}
    logger.info("Modèle et index prêts ; %d clé(s) d'API", nb_cles)
    yield
    logger.info("Arrêt de l'API")


app = FastAPI(
    title="Agent de résolution d'incidents IT",
    description="Qualifie un ticket (ML), le priorise (règles), retrouve la procédure (RAG) "
                "et la fait vérifier par une équipe d'agents. Chaque réponse cite sa source.",
    version=__version__,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.environ.get("CORS_ORIGINS", "").split(",") if o.strip()],
    allow_credentials=False,  # la clé passe dans un en-tête, pas dans un cookie
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-API-Key"],
)


@app.middleware("http")
async def journaliser(request: Request, call_next):
    rid = uuid.uuid4().hex[:8]
    debut = time.perf_counter()
    reponse = await call_next(request)
    duree = (time.perf_counter() - debut) * 1000
    if hasattr(app.state, "suivi"):
        app.state.suivi.requetes.append((request.url.path, reponse.status_code, duree))
    # entrée, décision, durée ; jamais le contenu du ticket
    logger.info(json.dumps({"id": rid, "route": request.url.path, "statut": reponse.status_code,
                            "ms": round(duree, 1)}))
    reponse.headers["X-Request-ID"] = rid
    reponse.headers.update(EN_TETES_SECURITE)
    if not request.url.path.startswith(("/docs", "/redoc")):
        reponse.headers["Content-Security-Policy"] = CSP
    return reponse


@app.exception_handler(StarletteHTTPException)
async def erreur_http(request: Request, exc: StarletteHTTPException) -> Response:
    if _au_contrat(request.url.path):
        return _erreur(exc.status_code, str(exc.detail), en_tetes=getattr(exc, "headers", None))
    return await http_exception_handler(request, exc)


@app.exception_handler(RequestValidationError)
async def erreur_validation(request: Request, exc: RequestValidationError) -> Response:
    if _au_contrat(request.url.path):
        corps = {"erreur": {"code": "ENTREE_INVALIDE",
                            "message": "Entrée refusée par le contrat de l'API",
                            "champs": [{"champ": ".".join(str(x) for x in e["loc"]),
                                        "message": e["msg"]} for e in exc.errors()]}}
        return JSONResponse(corps, status_code=422)
    return await request_validation_exception_handler(request, exc)


def limiter(request: Request) -> None:
    """Limitation de débit par clé (fenêtre glissante d'une minute) : protège du coût."""
    limite = int(os.environ.get("RATE_LIMIT_PAR_MINUTE", "120"))
    qui = (request.headers.get("Authorization") or request.headers.get(EN_TETE.model.name)
           or (request.client.host if request.client else "?"))
    fenetre = app.state.fenetres.setdefault(qui, deque())
    maintenant = time.monotonic()
    while fenetre and maintenant - fenetre[0] > 60:
        fenetre.popleft()
    if len(fenetre) >= limite:
        raise HTTPException(429, f"Plus de {limite} requêtes par minute", headers={"Retry-After": "60"})
    fenetre.append(maintenant)


CLIENT = [Depends(exiger("client", "admin")), Depends(limiter)]
ADMIN = [Depends(exiger("admin")), Depends(limiter)]
v1 = APIRouter()  # le contrat versionné : un changement incompatible créera /v2


def _classifier():
    if not hasattr(app.state, "classifier"):
        raise HTTPException(status_code=503, detail="Modèle non chargé")
    return app.state.classifier


def _proteger(fonction, *args):
    """ValueError : la faute du client (422) ; le reste : 500, détail dans le journal seulement."""
    try:
        return fonction(*args)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from None
    except HTTPException:
        raise
    except Exception:
        logger.exception("Erreur interne")
        raise HTTPException(status_code=500, detail="Erreur interne du serveur") from None


def _compter(resultat: dict[str, Any]) -> None:
    app.state.suivi.predictions += 1
    app.state.suivi.abstentions += resultat["status"] == "A_VERIFIER"


@app.get("/health", response_model=HealthResponse, summary="Santé de l'API (public, Docker)")
def health_check():
    return {"status": "OK", "model": _classifier().model_name}


@app.get("/info", response_model=InfoResponse, summary="Version, seuils et métriques (public)")
def info():
    m = app.state.metriques
    return {
        "version": __version__,
        "modele": _classifier().model_name,
        "seuil_abstention": SEUIL_ABSTENTION,
        "seuil_rag": SEUIL_RAG,
        "classes": [str(c) for c in _classifier().pipeline.classes_],
        "metriques": {k: v for k, v in m.items() if k not in {"reference_derive", "derive_demo"}},
        "redaction": redaction.backend(),
    }


@v1.post("/predict", response_model=PredictResponse, dependencies=CLIENT, summary="Classer un ticket")
def predict(request: PredictRequest):
    resultat = _proteger(_classifier().predict, request.text)
    _compter(resultat)
    return {**resultat, "text": request.text}


@v1.post("/predict/lot", response_model=LotResponse, dependencies=CLIENT, summary="Classer un lot")
def predict_lot(request: LotRequest):
    resultats = []
    for texte in request.textes:
        try:
            r = _proteger(_classifier().predict, texte)
            _compter(r)
            resultats.append({"text": texte, **r})
        except HTTPException as e:
            if e.status_code != 422:
                raise
            resultats.append({"text": texte, "label": "REFUS", "score": 0.0, "status": "REFUS"})
    resume = Counter(f"{r['label']} ({r['status']})" for r in resultats)
    return {"resultats": resultats, "resume": dict(sorted(resume.items()))}


@v1.post("/explain", response_model=ExplainResponse, dependencies=CLIENT,
          summary="Mots qui ont pesé dans la décision")
def explain(request: ExplainRequest):
    return _proteger(expliquer, request.text, _classifier().pipeline)


@v1.post("/resolve", response_model=ResolveResponse, dependencies=CLIENT,
          summary="Mission complète de l'équipe d'agents (ML, règles, RAG, vérification)")
def resolve(request: ResolveRequest):
    if not hasattr(app.state, "agent"):
        raise HTTPException(status_code=503, detail="Agent non initialisé")
    resultat = _proteger(app.state.agent.resoudre, request.text)
    app.state.suivi.predictions += 1
    app.state.suivi.abstentions += resultat["categorie"] == "INDETERMINE"
    logger.info(json.dumps({"mission": resultat["statut"], "categorie": resultat["categorie"],
                            "iterations": resultat["iterations"], "ms": resultat["duree_ms"]}))
    return resultat


@v1.post("/search", response_model=SearchResponse, dependencies=CLIENT,
          summary="Rechercher une procédure dans les runbooks")
def search(request: SearchRequest):
    passages = _proteger(app.state.agent.rag.rechercher, request.categorie, request.text)
    return {"passages": passages, "trouve": bool(passages)}


@v1.post("/drift", response_model=DriftResponse, dependencies=CLIENT,
          summary="Comparer un lot de tickets à la référence d'entraînement")
def drift(request: LotRequest):
    reference = app.state.metriques.get("reference_derive")
    if not reference:
        raise HTTPException(status_code=503, detail="Référence de dérive absente : python src/evaluate.py")
    return comparer(_proteger(signaux, request.textes, _classifier().pipeline), reference)


@v1.post("/feedback", status_code=201, dependencies=CLIENT,
          summary="Correction d'un technicien (alimente le réentraînement)")
def feedback(request: FeedbackRequest):
    chemin = Path(os.environ.get("INCIDENTS_RETOURS", "data/retours/retours.csv"))
    chemin.parent.mkdir(parents=True, exist_ok=True)
    nouveau = not chemin.exists()
    with chemin.open("a", newline="", encoding="utf-8") as f:
        ecrivain = csv.writer(f)
        if nouveau:
            ecrivain.writerow(["date", "Document", "categorie_predite", "Topic_group", "commentaire"])
        ecrivain.writerow([datetime.now().isoformat(timespec="seconds"), request.text,
                           request.categorie_predite, request.categorie_corrigee, request.commentaire])
    app.state.suivi.retours += 1
    return {"enregistre": True}


@v1.get("/stats", response_model=StatsResponse, dependencies=CLIENT,
         summary="Supervision : volume, erreurs, latence p95")
def stats():
    return app.state.suivi.resume()


@v1.post("/index", dependencies=ADMIN, summary="Reconstruire l'index des runbooks (admin)")
def reindexer():
    if not hasattr(app.state, "agent"):
        raise HTTPException(status_code=503, detail="Agent non initialisé")
    compte = _proteger(app.state.agent.rag.indexer_runbooks)
    return {"passages": sum(compte.values()), "par_runbook": compte}


@v1.post("/auth/token", response_model=JetonResponse, dependencies=[Depends(limiter)],
         summary="Connexion d'un compte (OAuth2, flux password) : renvoie un jeton Bearer")
def connexion(formulaire: Annotated[OAuth2PasswordRequestForm, Depends()]):
    try:
        compte = comptes.authentifier(formulaire.username, formulaire.password)
        jeton, duree = comptes.emettre_jeton(compte)
    except comptes.CompteBloque as e:
        _auditer("connexion", formulaire.username, False, "bloque")
        raise HTTPException(429, str(e), headers={"Retry-After": str(e.secondes)}) from None
    except comptes.AuthentificationRefusee as e:
        _auditer("connexion", formulaire.username, False, "refusee")
        raise HTTPException(401, str(e), headers={"WWW-Authenticate": "Bearer"}) from None
    except RuntimeError as e:
        raise HTTPException(503, str(e)) from None
    _auditer("connexion", compte["identifiant"], True)
    return {"access_token": jeton, "token_type": "bearer", "expires_in": duree,
            "identifiant": compte["identifiant"], "role": compte["role"]}


def _compte_courant(request: Request) -> str:
    qui = getattr(request.state, "qui", "")
    if not qui.startswith("compte:"):
        raise HTTPException(403, "Réservé aux comptes : connectez-vous avec un identifiant")
    return qui.removeprefix("compte:")


def _auditer(evenement: str, identifiant: str, succes: bool, detail: str = "") -> None:
    # journal d'audit : qui, quoi, résultat ; jamais de mot de passe ni de jeton
    logger.info(json.dumps({"audit": evenement, "identifiant": identifiant[:40], "succes": succes,
                            "detail": detail}, ensure_ascii=False))


@v1.get("/auth/moi", response_model=UtilisateurResponse, dependencies=CLIENT, summary="Mon compte")
def moi(request: Request):
    ident = _compte_courant(request)
    return next(c for c in comptes.lister() if c["identifiant"] == ident)


@v1.post("/auth/mot-de-passe", status_code=204, dependencies=CLIENT, summary="Changer mon mot de passe")
def changer_mot_de_passe(request: Request, corps: MotDePasseRequest):
    ident = _compte_courant(request)
    try:
        comptes.authentifier(ident, corps.ancien)
    except (comptes.AuthentificationRefusee, comptes.CompteBloque):
        raise HTTPException(403, "Mot de passe actuel incorrect") from None
    _proteger(lambda: comptes.modifier(ident, mot_de_passe=corps.nouveau))
    _auditer("mot_de_passe", ident, True)
    return Response(status_code=204)


@v1.get("/utilisateurs", response_model=list[UtilisateurResponse], dependencies=ADMIN,
        summary="Lister les comptes (admin)")
def lister_utilisateurs():
    return comptes.lister()


@v1.post("/utilisateurs", response_model=UtilisateurResponse, status_code=201, dependencies=ADMIN,
         summary="Créer un compte (admin)")
def creer_utilisateur(request: Request, corps: UtilisateurCreation):
    cree = _proteger(comptes.creer, corps.identifiant, corps.mot_de_passe, corps.role)
    _auditer("creation_compte", cree["identifiant"], True, f"par {getattr(request.state, 'qui', '?')}")
    return cree


@v1.patch("/utilisateurs/{identifiant}", response_model=UtilisateurResponse, dependencies=ADMIN,
          summary="Modifier un compte : rôle, activation, nouveau mot de passe (admin)")
def modifier_utilisateur(request: Request, identifiant: str, corps: UtilisateurModification):
    qui = getattr(request.state, "qui", "")
    if qui == f"compte:{identifiant}" and (corps.actif is False or corps.role == "user"):
        raise HTTPException(422, "Un administrateur ne peut ni se désactiver ni se retirer le rôle admin")
    if identifiant not in {c["identifiant"] for c in comptes.lister()}:
        raise HTTPException(404, f"Compte « {identifiant} » introuvable")
    modifie = _proteger(lambda: comptes.modifier(identifiant, role=corps.role, actif=corps.actif,
                                                  mot_de_passe=corps.mot_de_passe))
    _auditer("modification_compte", identifiant, True, f"par {qui}")
    return modifie


app.include_router(v1, prefix="/v1")
app.include_router(v1, deprecated=True)  # anciennes routes : même comportement, barrées dans /docs


def monter_interface(application: FastAPI, dossier: Path) -> bool:
    """Sert l'interface construite (npm run build) à la racine ; sans elle, l'API seule."""
    if not (dossier / "index.html").exists():
        logger.warning("Interface web absente (%s) : lancer « npm --prefix web run build »", dossier)
        return False
    # monté en dernier : /docs, /health et /v1/* gardent la priorité
    application.mount("/", StaticFiles(directory=dossier, html=True), name="interface")
    return True


monter_interface(app, Path(os.environ.get("INCIDENTS_WEB", Path(__file__).resolve().parents[1] / "incidents_app" / "web")))
