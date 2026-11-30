# Fiche de suivi, semaine 3 : finir, vérifier, livrer

> Placée à la racine du dépôt, à côté des fiches 1 et 2, à la demande de l'enseignant (un seul
> exemplaire). Même gabarit que les fiches précédentes. Commits et pull requests relus dans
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

## 3. Périmètre livré

| Rubrique | Votre réponse |
| --- | --- |
| Fonctions livrées et testées | classification parmi 8 catégories avec confiance ; abstention sous 0,60 ; priorité P1 à P4 ; procédure citée par RAG extractif ; lot CSV ; comptes `user` et `admin` ; équipe de 5 agents avec vérificateur ; surveillance de la dérive |
| Écarts avec la fiche de cadrage | interface web React au lieu de Streamlit ; comptes et rôles ajoutés ; calendrier ramené de 4 à 3 semaines (consigne du 16/11/2026). Écarts déclarés dans le compte rendu (section 2.3), soumis à la validation de l'enseignant. |
| Hors périmètre, inchangé | aucune action sur un poste, aucun modèle de langage payant, aucun outil de ticketing externe, tickets non anglais renvoyés à un humain |

## 4. Architecture et technologies

Inchangées depuis la fiche 2 ; ajouts de la semaine 3 :

| Composant | Choix réalisé | Dossier ou fichier dans le dépôt |
| --- | --- | --- |
| Conteneurisation | image Docker en trois étapes, non root (uid 10001), HEALTHCHECK, un seul port publié | `docker/Dockerfile.api`, `docker-compose.yml` (S3-3) |
| Intégration continue | vérification, puis construction de l'image à chaque pull request, publication sur ghcr.io depuis `main` | `.github/workflows/ci.yml` (S2-5, S3-3) |
| Évaluation | scripts de mesure du modèle, du RAG et de la rédaction | `src/evaluate.py`, `src/evaluer_rag.py`, `src/evaluer_redaction.py` (S3-2) |

## 5. Données

Inchangées : 47 837 tickets Kaggle (licence CC0), hors Git ; échantillon de 120 tickets versionné.

## 6. Critères de réussite : mesures finales

Mesures relues dans `models/metrics.json` ; détail dans `docs/evaluation.md`.

| Critère (fiche 1) | Valeur cible | Mesure finale | Atteint |
| --- | --- | --- | --- |
| F1 macro sur les 9 568 tickets de test | ≥ 0,85 | 0,868 | oui |
| Précision sur les tickets traités seuls, avec au moins 70 % de tickets traités seuls | ≥ 90 % | 94,2 % sur 78,4 % des tickets | oui |
| Latence p95 de `/v1/predict` | < 100 ms | 2 ms (mission complète `/v1/resolve` : 66 ms) | oui |
| Bon runbook (jeu d'or, tickets traités) | ≥ 90 % | 92,3 % (12 sur 13) | oui |

Progression depuis le tag `s2` : le modèle n'a pas changé ; la semaine 3 a ajouté les cas
limites testés, l'évaluation du RAG et de la dérive, et les limites connues (`docs/evaluation.md`,
section « Progression »).

## 7. Planning

Les 18 push du cours sont faits ; la version rendue est le tag `v1.0.0`.

| Push | Contenu | Auteur | Pull request |
| --- | --- | --- | --- |
| S3-1 | un test par cas limite sur `/v1` | Ishak Lamzouri | #18 |
| S3-2 | évaluation finale et limites connues | Ismail Amrani | #19 |
| S3-3 | Docker, image construite par la CI, paquet et installateur | Ishak Lamzouri | #20 |
| S3-4 | README complet, `CHANGELOG.md`, documentation finale | Ismail Amrani | #21 |
| S3-5 | cette fiche, compte rendu et support de soutenance | Ishak Lamzouri | #22 |
| S3-6 | tag `v1.0.0` et release GitHub | Ismail Amrani | release |

## 8. Travail réalisé en semaine 3

Chaque push est arrivé sur `main` par une pull request relue et fusionnée par l'autre membre.

| Membre | Ce que j'ai fait cette semaine | Lien vers mes contributions | Temps passé (heures) |
| --- | --- | --- | --- |
| Ishak Lamzouri | S3-1 tests des cas limites ; S3-3 Docker, construction de l'image dans la CI, paquet et installateur ; S3-5 cette fiche, compte rendu et support ; relecture et fusion des PR #19 et #21 | PR [#18](https://github.com/inazuma2004/Lamzouri_Ishak-Amrani_Ismail_Projet20/pull/18), [#20](https://github.com/inazuma2004/Lamzouri_Ishak-Amrani_Ismail_Projet20/pull/20), [#22](https://github.com/inazuma2004/Lamzouri_Ishak-Amrani_Ismail_Projet20/pull/22) | 14 (estimation) |
| Ismail Amrani | S3-2 évaluation finale et limites ; S3-4 documentation finale ; S3-6 version `v1.0.0` ; relecture et fusion des PR #18, #20 et #22 | PR [#19](https://github.com/inazuma2004/Lamzouri_Ishak-Amrani_Ismail_Projet20/pull/19), [#21](https://github.com/inazuma2004/Lamzouri_Ishak-Amrani_Ismail_Projet20/pull/21) | 10 (estimation) |

État du dépôt à la remise de la fiche :

- [x] Un test par cas limite, verts dans la CI (S3-1)
- [x] `docs/evaluation.md` à jour, chiffres reproductibles par les scripts (S3-2)
- [x] Image Docker construite par la CI, aucune clé dans le dépôt (S3-3)
- [x] README complet, `CHANGELOG.md`, schéma d'architecture (S3-4)
- [x] Cette fiche, compte rendu (`docs/rapport/rapport-final.pdf`) et support de soutenance (`docs/soutenance/`) (S3-5)
- [ ] Tag `v1.0.0` et release GitHub (S3-6, posés après la fusion de cette fiche)

## 9. Risques et points de blocage

| Risque ou blocage | Probabilité | Ce que nous ferons si cela arrive | Qui surveille |
| --- | --- | --- | --- |
| Démonstration en direct qui échoue (réseau, Docker) | faible | application lancée avant la séance ; captures de secours dans `docs/captures/` | Ishak Lamzouri |
| Question sur une erreur sûre d'elle (« license » classé Access) | forte | réponse préparée : erreur déclarée dans le jeu d'or, procédure citée qui permet de la voir, correction enregistrée | Ismail Amrani |

Questions toujours posées à l'enseignant : validation des changements de périmètre (interface
React, comptes) ; longueur attendue du compte rendu (la grille indique 6 pages et 30 pages ; le
modèle LaTeX demande 12 à 20 pages, ce que nous avons suivi).

## 10. Engagements pour la soutenance

| Engagement | Responsable | Comment on saura que c'est fait |
| --- | --- | --- |
| Démonstration de 12 minutes sur l'application conteneurisée | Ishak Lamzouri et Ismail Amrani | déroulé de `docs/guide_demarrage.md`, répété avant la séance |
| Chacun répond seul à au moins une question | Ishak Lamzouri et Ismail Amrani | questions préparées dans `docs/guide_demarrage.md` |

## Cadre réservé à l'enseignant

| Rubrique | Barème | Note |
| --- | --- | --- |
| Fiche de suivi de la semaine 3 (grille d'évaluation du 16/11/2026) | 10 |  |

Commentaire :
