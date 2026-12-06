# Journal des versions — incidents-app

## [1.2.0] — 2026-11-30 (version rendue du projet, tag `v1.0.0`)

Version évaluée par l'enseignant. Le tag Git `v1.0.0` suit la consigne du cours (un tag par
semaine : `s1`, `s2`, puis `v1.0.0`) ; le paquet `incidents-app` garde sa propre numérotation,
commencée aux TP (1.0.0 et 1.1.0 ci-dessous).

### Modifié
- **Interface web React** (`web/` : React 19, Vite, TypeScript, Tailwind CSS) à la place de
  Streamlit. Construite par `npm --prefix web run build` dans `incidents_app/web`, elle est servie
  par l'API sur `/` : un seul service et un seul port (8000). Cinq écrans : ticket (jauge avec le
  seuil, relais des cinq agents lu dans le journal de mission, procédure citée), lot CSV
  (répartition, histogramme des confiances, matrice vérité/prédiction, dérive, CSV annoté),
  procédures, supervision, modèle (critères, calibration, grille d'expériences). Connexion
  par compte (voir « Sécurité ») ; thème clair et sombre ; mouvement réduit respecté
- `incidents ui` lance l'API et ouvre le navigateur ; Docker : une seule image (étape Node pour
  construire l'interface), le service `ui` et `docker/Dockerfile.ui` sont supprimés ; la CI
  construit l'interface (contrôle de types TypeScript) avant les tests

- Interface robuste (support « Technologies et outils », p. 52, 56, 58) : chaque appel abandonné
  après 30 s avec un message distinct de « API injoignable » ; seul le dernier fichier déposé
  affiche son résultat ; import limité à 20 Mo et 20 000 tickets ; bouton « Changer de clé » sur
  téléphone ; tableau « Par catégorie » sans débordement à 390 px
- Tests de l'interface : `npm --prefix web test` (Vitest, 17 tests du client HTTP, lancés par la CI)
  et `npm --prefix web run e2e` (parcours complet dans Edge ou Chrome, 29 vérifications avec les comptes)
- Livrables : la roue embarque l'interface (`verifier_livrable.py` le contrôle) ; l'installateur
  vérifie qu'elle est servie par l'API installée

### Sécurité
- **Comptes et rôles** (`app/comptes.py`) : rôles `user` (qualifier, corriger) et `admin` (gère
  aussi les comptes et l'index). Connexion OAuth2 « password » (`POST /v1/auth/token`) qui rend
  un jeton JWT HS256 de 30 minutes, envoyé en `Authorization: Bearer` (RFC 6750) ; mots de passe
  hachés en Argon2id (OWASP) ; 12 caractères au moins, sans l'identifiant ; 5 échecs bloquent le
  compte 15 minutes ; même message et même coût de calcul pour un identifiant inconnu ; tout
  changement de compte (désactivation, rôle, mot de passe) révoque ses jetons ; il reste toujours
  un administrateur actif ; journal d'audit des connexions et des changements, sans secret
- Routes : `/v1/auth/token`, `/v1/auth/moi`, `/v1/auth/mot-de-passe`, `/v1/utilisateurs`
  (admin) ; les clés `X-API-Key` restent acceptées pour les scripts ; commande
  `incidents utilisateur creer|lister|desactiver` pour le premier administrateur
- En-têtes de sécurité sur toutes les réponses (CSP, `X-Frame-Options: DENY`, `nosniff`,
  `Referrer-Policy`) ; `.env.example` : `JWT_SECRET`, `JETON_DUREE_MINUTES`,
  `INCIDENTS_UTILISATEURS` ; Docker : volume `data/comptes`
- Interface : écran de connexion (afficher le mot de passe, gestionnaires de mots de passe
  acceptés), fin de session automatique, écran Administration (créer, changer le rôle,
  désactiver avec confirmation, réinitialiser le mot de passe, reconstruire l'index), menu du
  compte (changer son mot de passe), palette de commandes (Ctrl+K), notifications, thème clair,
  sombre ou celui du système

### Corrigé
- Recherche dans les runbooks : si un autre processus reconstruit l'index (`incidents index`),
  la recherche relit la nouvelle collection au lieu de répondre 500
  (`tests/test_rag.py::test_index_reconstruit_par_un_autre_processus`)

### Supprimé
- `ui/` (Streamlit), `tests/test_interface.py`, `.streamlit/`, dépendances `streamlit` et `plotly`

## [1.1.0] — 2026-11-14

Le projet couvre maintenant les semaines 7 à 11 du cours, au-delà des TP 1 à 6.

### Ajouté
- **Contrat d'API versionné** : routes sous `/v1` (les anciennes restent servies, marquées
  dépréciées dans `/docs`) ; `POST /v1/index`, réservée au rôle admin, reconstruit l'index des
  runbooks (une clé client reçoit 403 `ACCES_REFUSE`)
- **Calibration mesurée** (`calibration()` dans `src/evaluate.py`) : justesse réelle par tranche
  de score ; le modèle est sous-confiant, le seuil de 0,60 est prudent
- **Couverture des tests mesurée** (`pytest-cov`, 90 %) et exigée par la CI (`--cov-fail-under=85`) ;
  tests du mode dégradé de la rédaction (Ollama absent, lent ou muet)
- **Installateur Windows** (`installateur/`) : Python embarqué, roue, dépendances aux versions de
  l'entraînement et modèle d'embedding ; installation sans droits administrateur, PATH,
  menu Démarrer, désinstallation ; vérifié comme un client avant compilation
- **Vérification de la roue renforcée** (`scripts/verifier_livrable.py`) : `twine check`,
  `pip check`, version annoncée, texte vide refusé ; fiche de recette du faux client
  (`docs/recette_client.md`) ; procédure de retour arrière (`docs/deploiement.md`)
- **Suivi des expériences (S7)** : `src/experiences.py`, grille de six configurations dans MLflow
  (`models/mlflow.db`) ; **DVC** sur le jeu complet (remote local, cycle add/push/pull vérifié)
- **Équipe d'agents (S10)** : `incidents_app/equipe.py` : bus, Qualificateur, Priorisateur,
  Documentaliste, Rédacteur, Vérificateur, orchestrateur à boucle bornée ; `MANUEL.md`, `MEMOIRE.md`
- **Priorité P1 à P4 par règles métier** (`incidents_app/priorite.py`)
- **RAG par section (S9)** : runbooks réécrits (27 sections), citation « document > section »,
  recherche hybride dense + mots-clés, refus sous le seuil, jeu d'or de 17 requêtes
- **Rédaction facultative par Ollama** avec mode dégradé (`incidents_app/redaction.py`), mesurée sur les
  27 sections (`src/evaluer_redaction.py`) : aucune commande inventée, mais 9 s par réponse et des
  contresens ; elle reste désactivée par défaut
- **Semaine 11** : explication exacte par mots (`/explain`), surveillance de la dérive (`/drift`),
  journal JSON avec identifiant de requête et sans texte de ticket, limitation de débit (429),
  statistiques (`/stats`), corrections des techniciens (`/feedback`)
- Routes `/info`, `/predict/lot`, `/search` ; commandes `incidents resolve`, `index`, `ui`
- **Interface** refaite : cinq onglets, graphiques Plotly, file d'attente des techniciens
- **Docker (S8)** : deux images non root avec healthcheck, modèle monté en lecture seule, API non
  publiée, MLflow en troisième service ; CI en trois travaux (vérifier, construire, publier)
- Docs : `docs/evaluation.md`, `docs/limites.md`, `docs/agents.md`, `docs/deploiement.md`,
  `docs/guide_demarrage.md`

### Modifié
- **Réglages choisis sur un jeu de validation** (`src/experiences.py`) : la grille ne regarde plus
  le jeu de test, qui ne mesure que le modèle retenu ; la règle de choix est écrite dans le code
  (`choisir()`) et retient toujours C=4
- **Les runbooks voyagent dans la roue** (`scripts/preparer_roue.py`) : installé hors du dépôt, le
  paquet trouve ses procédures, et l'index s'écrit dans `~/.incidents-app` au lieu du dossier courant
- `incidents predict " "` et `incidents resolve " "` : `erreur : texte vide`, code 2, sans trace
- Interface (revue UI/UX) : icônes vectorielles Material à la place des emojis, frise des cinq agents
  lue dans le journal réel de la mission, pastille de priorité, badges de statut (texte + couleur),
  raccourci Ctrl+Entrée, états vides guidés, barres triées au lieu d'un camembert à neuf parts,
  colonnes de confiance en barres, anneau de focus visible, `prefers-reduced-motion` respecté
- Interface : jauge colorée selon la décision (un ticket non anglais au-dessus du seuil est orange),
  graduation 0 à 100 lisible, mesures formatées (%, ms), libellés de graphiques en français, barre
  de développement Streamlit masquée ; l'API encode une requête au démarrage (premier `/resolve` :
  50 ms au lieu de 2,8 s)
- Modèle : C=4 au lieu de C=1, retenu par la grille ; les sept seuils du cadrage sont atteints
  (couverture 63,6 % -> 78,4 %, bon runbook 81,8 % -> 92,3 %)
- Un ticket détecté comme français part chez un humain (raison « langue ») : mesuré, les tickets
  français validés étaient tous faux
- `scikit-learn` borné à `>=1.9,<1.10` dans `pyproject.toml` : le modèle se relit avec sa version

## [1.0.1] — 2026-11-14

### Ajouté
- `src/evaluate.py` : mesure des indicateurs métier du descriptif (couverture, précision des
  tickets couverts, taux global, pertinence des runbooks, latences p95), écrits dans `models/metrics.json`
- Jeu d'or de 20 tickets (`tests/jeu_or.csv`), erreurs connues déclarées en xfail strict
- `tests/test_metriques.py` : la CI vérifie les seuils sur `metrics.json` sans le modèle
- Test d'une panne du modèle : 500 sans détail interne
- `scripts/check_setup.py` : vrai diagnostic de l'environnement

### Corrigé
- Indexation RAG sur machine neuve : chromadb 1.5 lève `NotFoundError` (plantait l'API et le build Docker)
- `/predict` et `/resolve` : une panne répond 500 sans exposer l'exception ; un `ValueError` répond 422
- CORS : origines lues dans `CORS_ORIGINS` au lieu de `*`
- CI : Python 3.13 (version du modèle), PyTorch CPU, mypy épinglé, modèle de CI entraîné sur `data/sample/`
- Docker : `.env` exclu de l'image, clés fournies par `env_file`, healthcheck, Python 3.13

### Supprimé
- Restes du TP sentiment : `src/make_demo.py` (avis de démonstration), `src/download_dataset.py`
  (copiait des données de démo sous le nom du CSV Kaggle), wrappers `src/predict|rag|agent|cli.py` en double

## [1.0.0] — 2026-11-09

### Ajouté
- Paquet Python redistribuable `incidents-app` (roue + sdist), version 1.0.0
- Commande CLI `incidents` (predict, serve, --version)
- Modèle ML embarqué dans la roue : `incidents_app/models/incidents.joblib`
- Sécurisation de l'API par clé d'API (en-tête `X-API-Key`, rôles client/admin)
- Traitement par lot CSV dans l'interface Streamlit (3e onglet)
- Mini-RAG extractif local : 8 runbooks, ChromaDB, sentence-transformers (S9-S10)
- Agent autonome de résolution (ML → RAG, seuil d'incertitude 0,60)
- Tests unitaires et d'intégration (pytest), lint (ruff), typage (mypy)
- Dockerisation (Dockerfile, docker-compose.yml)

### Modifié
- Version du paquet passée de 0.6.0 à 1.0.0
- `__version__` du paquet `incidents_app` passé à 1.0.0
