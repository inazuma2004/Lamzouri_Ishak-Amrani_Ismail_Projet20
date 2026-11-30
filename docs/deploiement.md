# Déploiement : Docker et intégration continue (semaine 8)

## Deux services, une seule porte ouverte

```mermaid
flowchart LR
    N[Navigateur] -->|:8000, interface sur /, API sous /v1| API[api : FastAPI + agents + RAG + interface web React]
    API --- M[(./models, lecture seule)]
    ML[mlflow :5000, profil suivi] --- M
```

| Règle du cours | Mise en œuvre | Vérifié par |
|---|---|---|
| Image de base figée, jamais `latest` | `python:3.13.9-slim` | `tests/test_docker.py` |
| Étapes séparées : l'image livrée n'a ni Node.js, ni compilateur, ni cache pip | `interface` (Node : `npm ci`, `npm run build`), `construction` (venv), `execution` | idem |
| Dépendances copiées avant le code | `COPY docker/requirements-api.txt` avant `COPY app` ; `package-lock.json` avant `COPY web` | idem |
| Non root, `USER` avant `CMD` | utilisateur `service`, uid 10001 | `id -u` dans le conteneur : 10001 ; étape CI |
| `HEALTHCHECK` et écoute sur `0.0.0.0` | `/health` | `tests/test_docker.py` |
| Le modèle est monté, pas copié | `./models:/app/models:ro` ; `models/` et `*.joblib` dans `.dockerignore` | idem |
| L'interface est servie par l'API : même origine, ni CORS ni second service | `incidents_app/web` copié de l'étape `interface` ; aucun `localhost` dans les variables | idem |
| Un seul port publié | `8000:8000` sur `api` ; les routes `/v1` exigent une clé (401 sans clé) | `tests/test_docker.py`, `tests/test_securite.py` |
| Pas de secret dans l'image | `.env` dans `.dockerignore`, fourni par `env_file` (dont `JWT_SECRET`) | idem |
| Comptes conservés entre deux redémarrages | volume `./data/comptes`, `INCIDENTS_UTILISATEURS=/app/data/comptes/utilisateurs.json` ; premier admin : `docker compose exec api incidents utilisateur creer admin --role admin` | `docker-compose.yml` |

## Mesures (Windows 11, Docker 29.1.3, 14/11/2026, avant le passage à React)

| Mesure | Valeur |
|---|---|
| Image API | 626 Mo (PyTorch CPU, sentence-transformers, ChromaDB, modèle d'embedding pré-téléchargé) |
| Image interface Streamlit (supprimée le 19/11/2026) | 896 Mo ; l'interface React ajoute environ 0,7 Mo de fichiers statiques à l'image API |
| Reconstruction après une ligne de code (couche des dépendances en cache) | 3 s |
| Démarrage de la pile jusqu'à « healthy » (API puis interface Streamlit) | 66 s ; à remesurer avec l'image unique |
| Première construction | plusieurs minutes, non chronométrée (mesure interrompue) |

L'interface Streamlit pesait plus que l'API (pandas, pyarrow, altair, Plotly). Son remplacement par
une interface React construite en fichiers statiques supprime cette image : Node.js ne sert qu'à la
construction et n'entre pas dans l'image livrée.

**Vérification de bout en bout dans les conteneurs (14/11/2026, avant React)** : `POST /resolve` depuis le conteneur `ui`
rend Access, VALIDE, P2, 2 itérations, source `Access.md > Compte verrouillé` ; sans clé, 401 ;
les journaux de l'API ne contiennent pas le texte du ticket.

## Intégration continue (`.github/workflows/ci.yml`)

1. **vérifier** : Node 22 (`npm ci`, contrôle de types TypeScript, build Vite de l'interface), Python 3.13, ruff, mypy, modèle de CI entraîné sur `data/sample/`, pytest
   (la qualité du modèle complet est relue dans `models/metrics.json`).
2. **construire** (après vérifier) : l'image de l'application, avec cache GitHub Actions ; échec si une
   image tourne en root.
3. **publier** (après construire, seulement sur `main` et sur un push) : images poussées sur
   GHCR, étiquetées par le SHA du commit pour pouvoir revenir à la version d'avant.

Une pull request vérifie et construit, mais ne publie rien.

## Commandes

```powershell
copy .env.example .env                 # mettre de vraies clés (16 caractères minimum)
docker compose up --build -d           # http://localhost:8000 (interface), /docs (API)
docker compose --profile suivi up -d   # + MLflow sur http://localhost:5000
docker compose logs -f api             # journal JSON : route, statut, durée, jamais le ticket
docker compose down
```

L'image MLflow (`ghcr.io/mlflow/mlflow:v3.18.0`) n'a pas été tirée pendant ces essais : c'est
pourquoi le service est en profil facultatif.

## Retour arrière

**Quand revenir en arrière.** Une nouvelle version est retirée si l'un de ces contrôles échoue
après sa mise en service : `/health` ne répond pas `OK` ; `tests/test_metriques.py` échoue sur
le `models/metrics.json` livré (un seuil du cadrage n'est plus tenu) ; dans l'onglet Supervision,
plus de 1 % de réponses 5xx ou une latence p95 de `/v1/resolve` au-dessus de 100 ms ; une alerte
de dérive sur les tickets du jour. Une alerte de dérive seule déclenche une campagne d'étiquetage,
pas un retour arrière automatique (`docs/limites.md`).

**Les services (API, interface).** Chaque version a ses images, étiquetées par son numéro en
local et par le SHA du commit sur GHCR. Revenir à la version précédente :

```powershell
docker compose down
# dans docker-compose.yml : image: incidents-api:<version précédente> (idem pour incidents-ui)
docker compose up -d
docker compose ps                      # api et ui « healthy »
```

Sans les images, on les reconstruit depuis l'étiquette Git : `git checkout v<version>`, puis
`docker compose up --build -d`.

**Le modèle.** Le binaire n'est pas dans Git, mais il se reconstruit à l'identique : à
l'étiquette voulue, `dvc pull` rapporte le même jeu (empreinte md5 dans
`data/all_tickets_processed_improved_v3.csv.dvc` ; le stockage DVC est un dossier local,
`data/stockage_dvc` : sur une autre machine, on reprend le fichier Kaggle et `dvc status`
vérifie que son empreinte est la bonne), et `python src/train.py --csv
data/all_tickets_processed_improved_v3.csv --C 4` refait le même découpage et le même
apprentissage (graine 42). Contrôle : le `models/metrics.json` régénéré doit être celui de
l'étiquette (`git diff models/metrics.json` vide). La roue de chaque release embarque aussi son
modèle : `pip install incidents_app-<version>-py3-none-any.whl` rend la commande `incidents` de
cette version sans rien réentraîner.

**L'index des runbooks** se reconstruit seul au démarrage quand les runbooks changent (empreinte
des sections) ; un administrateur peut aussi le forcer par `POST /v1/index`.
