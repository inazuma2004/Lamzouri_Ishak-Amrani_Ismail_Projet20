# Fiche de suivi, semaine 2 : version minimale de bout en bout

> Placée à la racine du dépôt, à côté de la fiche 1, à la demande de l'enseignant (un seul
> exemplaire). Même gabarit que la fiche de la semaine 1. Commits et pull requests relus dans
> l'historique de `main` le 30/11/2026.

## 1. Identification du groupe

| Élément | Votre réponse |
| --- | --- |
| Nom du groupe | G3, IAD (IA et Data), binôme Lamzouri-Amrani |
| Titre du projet | incidentsIT : agent de résolution d'incidents IT |
| Sujet : numéro du catalogue | n° 20, « Agent autonome de résolution d'incidents IT » |
| Adresse du dépôt GitHub | https://github.com/inazuma2004/Lamzouri_Ishak-Amrani_Ismail_Projet20 |
| Enseignant ajouté au dépôt (oui ou non) | Oui : compte `@Larhlimi`, collaborateur du dépôt |
| Date de remise de la fiche | 30/11/2026 |

| Nom et prénom | Compte GitHub | Rôle principal dans le projet |
| --- | --- | --- |
| Lamzouri Ishak | [@inazuma2004](https://github.com/inazuma2004) | modèle de classification, API FastAPI et comptes, intégration continue, cas limites, Docker |
| Amrani Ismail | [@Amaranix](https://github.com/Amaranix) | jeu d'évaluation et mesures, interface web React, évaluation finale, documentation finale |

## 2. Sujet et besoin

Inchangés depuis la fiche 1 : le technicien de support colle un ticket ; l'application le classe
parmi 8 catégories, fixe sa priorité, cite la procédure à suivre et renvoie à un humain les tickets
sur lesquels elle n'est pas sûre d'elle (confiance sous 0,60).

## 3. Périmètre

| Rubrique | Votre réponse |
| --- | --- |
| Version minimale livrée cette semaine | Le technicien se connecte à l'interface web, colle un ticket ; l'interface appelle l'API (`POST /v1/resolve`) ; l'écran affiche la catégorie, la jauge de confiance marquée au seuil 0,60, la priorité, la procédure citée avec sa source, ou `A_VERIFIER` sous le seuil. Même parcours en ligne de commande : `incidents predict "<ticket>"`. |
| Fonctions 1 et 2 (indispensables) | Livrées et testées : classification parmi 8 catégories avec confiance (S2-1) ; abstention sous 0,60 avec statut `A_VERIFIER` (S2-1, affichée par S2-4). |
| Fonction 3 (si le temps le permet) | Livrée : lot CSV dans l'interface et procédure citée par le RAG extractif (8 runbooks, 27 sections). |
| Hors périmètre | Inchangé : aucune action sur un poste, aucun modèle de langage payant, aucun outil de ticketing externe, tickets non anglais renvoyés à un humain. |

## 4. Architecture et technologies

| Composant | Choix réalisé | Dossier ou fichier dans le dépôt |
| --- | --- | --- |
| Cœur : modèle | TF-IDF (mots et paires de mots, `min_df=2`) + régression logistique `C=4`, `class_weight="balanced"` | `src/train.py`, `incidents_app/predict.py` (S2-1) |
| API | FastAPI + Pydantic v2 : `/health` public ; `/v1/predict`, `/v1/resolve` protégées (jeton d'un compte `user` ou `admin`, ou clé `X-API-Key`) ; erreurs `{"erreur": {"code", "message"}}` | `app/` (S2-3) |
| Agents et RAG | 5 agents (bus de messages, boucle bornée à 3 itérations) ; RAG extractif ChromaDB + MiniLM-L6-v2 | `incidents_app/equipe.py`, `incidents_app/rag.py`, `data/runbooks/` (S2-3) |
| Interface | React 19 + Vite + TypeScript, servie par l'API sur le port 8000 | `web/` (S2-4) |
| Qualité | GitHub Actions : Vitest et build de l'interface, Ruff, mypy, pytest avec couverture minimale de 85 % | `.github/workflows/ci.yml` (S2-5) |

## 5. Données

Inchangées : 47 837 tickets Kaggle (licence CC0), hors Git ; échantillon de 120 tickets versionné
dans `data/sample/`. Découpage stratifié, graine 42 : 38 269 tickets d'entraînement (dont 7 654 de
validation pour choisir les réglages) et 9 568 de test, consultés une seule fois.

## 6. Critères de réussite : première mesure (semaine 2)

Mesures relues dans `models/metrics.json` (versionné) et détaillées dans `docs/evaluation.md`.

| Critère | Valeur cible | Mesure au tag `s2` | Atteint |
| --- | --- | --- | --- |
| F1 macro sur les 9 568 tickets de test | ≥ 0,85 | 0,868 | oui |
| Précision sur les tickets traités seuls, avec au moins 70 % de tickets traités seuls | ≥ 90 % | 94,2 % sur 78,4 % des tickets | oui |
| Latence p95 de `/v1/predict` | < 100 ms | 2 ms | oui |
| Jeu d'or de 20 tickets | — | 12 justes, 5 abstentions, 3 erreurs connues déclarées en `xfail` | — |

**Démonstration de la semaine 2 (trois cas tirés au hasard).** Commande qui tire trois tickets du
jeu d'or, puis classement de chacun :

```powershell
python -c "import csv,random; l=list(csv.DictReader(open('tests/jeu_or.csv',encoding='utf-8'))); [print(r['attendu'],'|',r['text']) for r in random.sample(l,3)]"
incidents predict "<texte du ticket tiré>"
```

## 7. Planning : ce qui reste pour la semaine 3

| Push | Contenu | Responsable |
| --- | --- | --- |
| S3-1 | cas limites testés : texte vide ou trop long, modèle de langue indisponible, abstention | Ishak Lamzouri |
| S3-2 | évaluation finale : RAG, dérive, limites connues | Ismail Amrani |
| S3-3 | installation sur un clone neuf, Docker et Docker Compose | Ishak Lamzouri |
| S3-4 | README complet, `CHANGELOG.md`, schéma à jour | Ismail Amrani |
| S3-5 | fiche 3, compte rendu, support de soutenance | Ishak Lamzouri |
| S3-6 | tag `v1.0.0` et release GitHub | Ismail Amrani |

## 8. Travail réalisé en semaine 2

Chaque push est arrivé sur `main` par une pull request relue et fusionnée par l'autre membre.

| Membre | Ce que j'ai fait cette semaine | Lien vers mes commits | Temps passé (heures) |
| --- | --- | --- | --- |
| Ishak Lamzouri | S2-1 pipeline entraîné, fonction de prédiction et `incidents predict` (PR #12) ; S2-3 API FastAPI, comptes, agents, RAG et leurs tests (PR #14) ; S2-5 intégration continue (PR #16) ; relecture et fusion des PR #13 et #15 | [`24085b1`](https://github.com/inazuma2004/Lamzouri_Ishak-Amrani_Ismail_Projet20/commit/24085b1), [`0b2e982`](https://github.com/inazuma2004/Lamzouri_Ishak-Amrani_Ismail_Projet20/commit/0b2e982), [`795e537`](https://github.com/inazuma2004/Lamzouri_Ishak-Amrani_Ismail_Projet20/commit/795e537) | 14 (estimation) |
| Ismail Amrani | S2-2 jeu d'or de 20 tickets, contrôle des seuils et première mesure (PR #13) ; S2-4 interface web React et captures (PR #15) ; S2-6 cette fiche ; relecture et fusion des PR #12, #14 et #16 | [`d528a44`](https://github.com/inazuma2004/Lamzouri_Ishak-Amrani_Ismail_Projet20/commit/d528a44), [`6dcac6e`](https://github.com/inazuma2004/Lamzouri_Ishak-Amrani_Ismail_Projet20/commit/6dcac6e) | 10 (estimation) |

État du dépôt à la remise de la fiche :

- [x] Cœur du projet et ses tests, exemple d'appel dans le README (S2-1)
- [x] 20 cas avec la réponse attendue, première mesure dans `docs/evaluation.md` (S2-2)
- [x] API : `/health`, route principale, entrées validées, erreurs au format stable, documentation `/docs` (S2-3)
- [x] Interface reliée à l'API, captures dans `docs/captures/` (S2-4)
- [x] Intégration continue verte sur `main` (S2-5)
- [x] Cette fiche, README à jour (lancement en trois étapes), tag `s2` (S2-6)

## 9. Risques et points de blocage

| Risque ou blocage | Probabilité | Ce que nous ferons si cela arrive | Qui surveille |
| --- | --- | --- | --- |
| Erreur sûre d'elle au-dessus du seuil (« license » classé Access à 1,00) | moyenne | Erreurs déclarées dans le jeu d'or ; procédure citée pour que le technicien voie l'erreur ; corrections enregistrées pour le réentraînement | Ismail Amrani |
| CI longue (PyTorch, modèle d'embedding) | moyenne | PyTorch CPU seulement, cache pip et npm dans le workflow | Ishak Lamzouri |
| Image Docker à reconstruire depuis le passage à React | forte | Reconstruction et vérification au push S3-3, mesures dans `docs/deploiement.md` | Ishak Lamzouri |

Questions toujours posées à l'enseignant : le tag `v1.0.0` du TP 4 (à libérer pour la release
finale) ; la validation des changements de périmètre (interface React au lieu de Streamlit, comptes
`user` et `admin`).

## 10. Engagements pour la semaine 3

| Engagement | Responsable | Comment on saura que c'est fait |
| --- | --- | --- |
| Un test par cas limite (texte vide ou trop long, modèle de langue indisponible, abstention) | Ishak Lamzouri | `tests/test_limites.py` vert dans la CI |
| Évaluation finale comparée aux critères de la fiche 1, limites connues | Ismail Amrani | `docs/evaluation.md` et `docs/limites.md` à jour, chiffres reproductibles par `src/evaluate.py` |
| Lancement en une commande dans Docker, vérifié sur un clone neuf | Ishak Lamzouri | `docker compose up --build` suivi dans le README ; image construite par la CI |

## Cadre réservé à l'enseignant

| Rubrique | Barème | Note |
| --- | --- | --- |
| Fiche de suivi de la semaine 2 (grille d'évaluation du 16/11/2026) | 10 |  |

Commentaire :
