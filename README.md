# incidentsIT : agent de résolution d'incidents IT (projet 20)

> **Module :** Développement et déploiement d'applications intelligentes, 2026-2027
> **Enseignant :** A. Larhlimi
> **Groupe :** G3, IAD (IA et Data)
> **Sujet :** n° 20 du catalogue, « Agent autonome de résolution d'incidents IT » ; fiche de cadrage : [`Lamzouri-Amrani_Projet20.md`](Lamzouri-Amrani_Projet20.md)

| Membre | Compte GitHub | Rôle principal |
| --- | --- | --- |
| Ishak Lamzouri | [@inazuma2004](https://github.com/inazuma2004) | dépôt et intégration continue, commande `incidents`, modèle de classification, API FastAPI, cas limites, Docker |
| Ismail Amrani | [@Amaranix](https://github.com/Amaranix) | jeu d'évaluation et mesures, interface web React, évaluation finale, documentation finale |

## Documents du projet

Les fiches demandées par l'enseignant sont à la racine du dépôt, en un seul exemplaire chacune.

| Document | Fichier | Contenu |
| --- | --- | --- |
| Fiche de cadrage | [`Lamzouri-Amrani_Projet20.md`](Lamzouri-Amrani_Projet20.md) | besoin, périmètre, approche, critères de réussite, questionnaire de cadrage |
| Dossier de lancement (semaine 1) | [`Dossier_de_lancement_semaine1.md`](Dossier_de_lancement_semaine1.md) | les 4 livrables consolidés, remis le 09/11/2026 ; détail livrable par livrable dans [`docs/semaine1/`](docs/semaine1/) |
| Fiche de suivi, semaine 1 | [`Fiche_de_suivi_semaine1.md`](Fiche_de_suivi_semaine1.md) | les 10 rubriques du gabarit de l'enseignant (5 points) |
| Fiche de suivi, semaine 2 | [`Fiche_de_suivi_semaine2.md`](Fiche_de_suivi_semaine2.md) | version minimale de bout en bout, première mesure, push S2-1 à S2-6 |
| Fiche de suivi, semaine 3 | [`Fiche_de_suivi_semaine3.md`](Fiche_de_suivi_semaine3.md) | mesures finales, push S3-1 à S3-6, préparation de la soutenance |
| Compte rendu | [`docs/rapport/rapport-final.pdf`](docs/rapport/rapport-final.pdf) | sur le modèle LaTeX de l'enseignant ; sources dans `docs/rapport/` |
| Support de soutenance | [`docs/soutenance/soutenance.pdf`](docs/soutenance/soutenance.pdf) | 7 diapositives (version 2, demandée par l'enseignant) sur son modèle de présentation : graphiques et schémas ; source et graphiques dans `docs/soutenance/` |
| Évaluation | [`docs/evaluation.md`](docs/evaluation.md) | mesures comparées aux critères de la fiche 1, RAG, dérive, progression entre `s2` et `v1.0.0` |
| Limites connues | [`docs/limites.md`](docs/limites.md) | ce que le système refuse volontairement et ses défauts mesurés |
| Déploiement | [`docs/deploiement.md`](docs/deploiement.md) | Docker, intégration continue, retour arrière |
| Démarrage et démonstration | [`docs/guide_demarrage.md`](docs/guide_demarrage.md) | commandes, mesures, déroulé de la démonstration |
| Journal des versions | [`CHANGELOG.md`](CHANGELOG.md) | changements de chaque version |
| Jalons et push GitHub | [`Jalons_Push_GitHub_Projet20.md`](Jalons_Push_GitHub_Projet20.md) | les 18 push : branche, contenu, auteur, preuve ; tags `s1`, `s2`, `v1.0.0` |
| Architecture | [`docs/architecture.md`](docs/architecture.md) | schéma Mermaid et composant -> dossier -> push |
| Équipe | [`docs/equipe.md`](docs/equipe.md) | une ligne par membre, poussée depuis son propre compte |
| Rapport de conception | [`docs/cadrage/rapport_conception_initiale.md`](docs/cadrage/rapport_conception_initiale.md) | choix de l'approche et défense du RAG extractif |
| Données | [`data/README.md`](data/README.md) | origine, colonnes, classes, échantillon versionné |
| Vidéos de cadrage | [`docs/media/`](docs/media/) | présentations d'Ishak Lamzouri et d'Ismail Amrani, avec leur script |

## Ce que fait l'application

Un technicien du helpdesk colle la description d'un ticket, rédigée en anglais comme les tickets
d'entraînement. L'application :

1. classe le ticket dans l'une des 8 catégories du dataset, avec un score de confiance ;
2. sous un score de 0,60, ne décide pas : le ticket est marqué `A_VERIFIER` et confié à un
   technicien ;
3. fixe une priorité de P1 à P4 par des règles métier écrites (un utilisateur bloqué donne P2) ;
4. cite, mot pour mot, la section de runbook qui s'applique (`Access.md > Compte verrouillé`),
   ou n'en cite aucune si aucune section ne dépasse le seuil de pertinence ;
5. fait contrôler la réponse par un agent vérificateur (source citée, équipe d'escalade, aucune
   consigne recopiée depuis le ticket) avant de l'afficher.

Exemple : « Cannot connect to the VPN since this morning, my password expired » donne
`Access`, confiance 88 %, priorité `P2`, statut `VALIDE`, section
« Access.md > Connexion VPN impossible ».

Le jeu de données ne contient que des tickets en anglais : un ticket rédigé dans une autre langue
part chez un technicien. L'application ne répare rien elle-même ; elle propose une procédure.

## Installation

Python 3.13 (les versions de `requirements.txt` sont celles qui ont entraîné le modèle).
Compter environ 2 Go et une dizaine de minutes : PyTorch est installé en version CPU, sans CUDA.

```powershell
git clone https://github.com/inazuma2004/Lamzouri_Ishak-Amrani_Ismail_Projet20.git
cd Lamzouri_Ishak-Amrani_Ismail_Projet20
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1                    # Linux, macOS : source .venv/bin/activate
pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
copy .env.example .env                          # Linux, macOS : cp .env.example .env
```

`.env` reste sur le poste (il est dans `.gitignore`). Y remplacer les valeurs d'exemple :
`JWT_SECRET` (au moins 32 caractères, signe les sessions) et les clés de `API_KEYS` (au moins
16 caractères, pour les scripts) :
`python -c "import secrets; print(secrets.token_urlsafe(48))"`.

## Lancer l'application en trois étapes

Dans l'environnement activé, à la racine du dépôt (Node.js 22 sert seulement à construire
l'interface) :

```powershell
# 1. installer la commande incidents et construire l'interface web
pip install -e . ; npm --prefix web ci ; npm --prefix web run build
# 2. entraîner le modèle et créer un premier compte (rôle admin)
python src/train.py --csv data/all_tickets_processed_improved_v3.csv --C 4 ; incidents utilisateur creer admin --role admin
# 3. lancer : l'API sert l'interface sur http://127.0.0.1:8000 (documentation de l'API sur /docs)
incidents ui
```

Sans le CSV complet (hors Git), `python src/train.py --csv data/sample/tickets_sample.csv --min-df 1`
entraîne un modèle de démonstration sur l'échantillon versionné. Les tests se lancent avec
`pytest -q`.

### Avec Docker, en une commande

Une fois `.env` rempli et le modèle entraîné (étape 2 ci-dessus), sans Python ni Node.js à
installer pour le reste :

```powershell
docker compose up --build -d                                           # http://localhost:8000
docker compose exec api incidents utilisateur creer admin --role admin  # premier compte
```

L'image tourne sans droits administrateur (uid 10001), le modèle y est monté en lecture seule et
un seul port est publié. Détails et mesures : [`docs/deploiement.md`](docs/deploiement.md).

## Avancement du dépôt

Le dépôt suit la liste des 18 push du cours : six par semaine, chacun sur sa branche et fusionné
par une pull request relue par l'autre membre. Détail des push, de leur auteur et de leur preuve :
[`Jalons_Push_GitHub_Projet20.md`](Jalons_Push_GitHub_Projet20.md).

| Semaine | Push | Contenu pour ce projet | Tag |
| --- | --- | --- | --- |
| 1 | S1-1 à S1-6 | structure du dépôt, équipe, environnement figé, commande `incidents` minimale et son test, données et architecture, fiche de suivi 1 | `s1` |
| 2 | S2-1 à S2-6 | modèle TF-IDF + régression logistique et fonction de prédiction, jeu d'or de 20 tickets et script d'évaluation, API FastAPI, interface web React servie par l'API, CI (pytest, Ruff, build de l'interface), fiche 2 | `s2` |
| 3 | S3-1 à S3-6 | cas limites (texte vide, score faible, service indisponible), évaluation finale, installation sur clone neuf et Docker, documentation finale, fiche 3, compte rendu et support, release | `v1.0.0` |

Mesures au tag `s2`, sur les 9 568 tickets de test : F1 macro 0,868, 78,4 % des tickets traités
sans humain, 94,2 % de réponses justes parmi eux. Détail et commandes de reproduction :
[`docs/evaluation.md`](docs/evaluation.md).

## Données

[IT Service Ticket Classification Dataset](https://www.kaggle.com/datasets/adisongoh/it-service-ticket-classification-dataset)
(Kaggle, licence CC0) : 47 837 tickets, 2 colonnes (`Document` : texte du ticket, déjà nettoyé, en
minuscules et presque sans ponctuation ; `Topic_group` : catégorie), aucune valeur manquante,
aucun doublon.

| Catégorie | Tickets | Part |
| --- | --- | --- |
| Hardware | 13 617 | 28,5 % |
| HR Support | 10 915 | 22,8 % |
| Access | 7 125 | 14,9 % |
| Miscellaneous | 7 060 | 14,8 % |
| Storage | 2 777 | 5,8 % |
| Purchase | 2 464 | 5,2 % |
| Internal Project | 2 119 | 4,4 % |
| Administrative rights | 1 760 | 3,7 % |

Le fichier complet (14 Mo) reste hors Git. Le dépôt versionne un échantillon :
[`data/sample/tickets_sample.csv`](data/sample/tickets_sample.csv), 120 tickets, 15 par
catégorie. Détails : [`data/README.md`](data/README.md).

## Pourquoi cette approche (grille du cours)

- **Pas de règles seules pour la catégorie :** un même problème s'écrit de dizaines de façons
  (« vpn down », « cannot connect remote access ») ; une liste de mots-clés ne couvre pas ces
  formulations.
- **Apprentissage supervisé pour la catégorie :**
  - (a) données étiquetées : 47 837 tickets déjà classés par des techniciens ;
  - (b) vérifiabilité : F1 macro sur un jeu de test disjoint, et mots qui ont pesé dans chaque
    décision ;
  - (c) coût et latence : sur CPU, sans GPU ni API payante, environ 2 ms par ticket (p95 mesuré
    sur le prototype) ;
  - (d) conséquence d'une erreur : un ticket mal routé perd du temps ; sous 0,60 de confiance, un
    humain tranche.
- **Règles pour la priorité, recherche documentaire (RAG extractif) pour la procédure :** la
  priorité doit s'expliquer, et la procédure doit venir d'un document interne, citée.

## Exemple : classer un ticket (push S2-1)

```bash
pip install -r requirements.txt && pip install -e .
python src/train.py --csv data/all_tickets_processed_improved_v3.csv   # écrit models/incidents.joblib
incidents predict "please reset my password my account is locked"
```

```json
{"label": "Access", "score": 1.0, "status": "VALIDE", "raison": null}
```

Sous le seuil de confiance (0,60), la catégorie n'est pas donnée : le ticket part chez un humain.

```text
$ incidents predict "ok"
{"label": "INDETERMINE", "score": 0.2954, "status": "A_VERIFIER", "raison": "confiance"}
```

Sans le CSV complet (hors Git), `--csv data/sample/tickets_sample.csv --min-df 1` entraîne un
modèle de démonstration sur l'échantillon versionné.

## Limites

L'application ne comprend que l'anglais (un ticket dans une autre langue part chez un technicien)
et le vocabulaire de son jeu de données. Certaines erreurs passent le seuil avec une forte
confiance (« license » est classé Access à 1,00, au lieu de Purchase) : la procédure citée permet
au technicien de les voir. Elle n'exécute aucune action sur un poste. Liste complète, chaque
limite reliée au test ou à la mesure qui l'établit : [`docs/limites.md`](docs/limites.md).

## Organisation du dépôt

```text
.
├── app/                              # API FastAPI : routes /v1, comptes, sécurité, schémas
├── incidents_app/                    # le paquet : prédiction, agents, RAG, priorité, commande incidents
├── src/                              # entraînement, grille MLflow, évaluation complète
├── web/                              # interface React (Vite, TypeScript), tests Vitest et recette
├── data/
│   ├── README.md                     # le dataset Kaggle : origine, colonnes, classes
│   ├── runbooks/                     # 8 procédures internes, base du RAG
│   └── sample/tickets_sample.csv     # 120 tickets, 15 par catégorie
├── models/metrics.json               # mesures du modèle (le fichier .joblib reste hors Git)
├── tests/                            # tests pytest et les deux jeux d'or
├── docker/, docker-compose.yml       # image en trois étapes, un seul service publié
├── installateur/                     # installateur Windows (setup.exe joint à la release)
├── scripts/                          # description des données, index, roue, vérification du livrable
├── docs/                             # architecture, évaluation, limites, déploiement, captures, rapport
├── .github/workflows/ci.yml          # intégration continue
├── Fiche_de_suivi_semaine1.md … semaine3.md   # fiches à la racine, à la demande de l'enseignant
├── Dossier_de_lancement_semaine1.md, Lamzouri-Amrani_Projet20.md, Jalons_Push_GitHub_Projet20.md
├── CHANGELOG.md, pyproject.toml, requirements.txt, .env.example
└── README.md
```
