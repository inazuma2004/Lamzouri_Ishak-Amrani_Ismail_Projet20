# Évaluation : ce qui a été mesuré, comment, et ce qu'on en conclut

Toutes les valeurs ci-dessous sont relues dans `models/metrics.json` (versionné, relu par la CI
dans `tests/test_metriques.py`). Elles se régénèrent en quatre commandes :

```powershell
python src/train.py --csv data/all_tickets_processed_improved_v3.csv --C 4   # modèle + F1
python src/evaluate.py --csv data/all_tickets_processed_improved_v3.csv      # seuils métier + dérive
python src/evaluer_rag.py                                                    # RAG, jeu d'or de 17 requêtes
python src/experiences.py --relire                                           # grille MLflow -> metrics.json
```

## 1. Le modèle (semaines 2 et 7)

Jeu : 47 837 tickets Kaggle, 8 catégories. Découpage stratifié 80/20, graine 42, fait **avant**
la vectorisation (38 269 tickets d'entraînement, 9 568 de test jamais vus).

### La grille d'expériences MLflow

Six configurations (`src/experiences.py`, base `models/mlflow.db`), comparées sur un **jeu de
validation** : 20 % de la part d'entraînement (7 654 tickets ; apprentissage sur 30 615). Le jeu
de test n'intervient pas dans le choix : régler un réglage d'après le test le rendrait optimiste.
Il ne sert qu'une fois, à mesurer le modèle retenu, réentraîné sur les 38 269 tickets.

| Classifieur | n-grammes | C | F1 macro | Couverture à 0,60 | Précision des couverts | Durée |
|---|---|---|---|---|---|---|
| logreg | (1,2) | 10 | 0,8633 | 82,8 % | 92,6 % | 30 s |
| LinearSVC calibré | (1,2) | 0,5 | 0,8625 | 84,1 % | 92,2 % | 5 s |
| **logreg (retenu)** | **(1,2)** | **4** | **0,8620** | **76,6 %** | **94,1 %** | 26 s |
| logreg (référence initiale) | (1,2) | 1 | 0,8548 | 60,7 % | 96,4 % | 17 s |
| logreg | (1,1) | 1 | 0,8516 | 69,0 % | 94,5 % | 4 s |
| ComplementNB | (1,2) | 0,3 | 0,8005 | 39,2 % | 97,1 % | 3 s |

**Choix, par une règle écrite avant de regarder le test** (`choisir()` dans `src/experiences.py`) :
garder les configurations qui tiennent les seuils du cadrage (couverture ≥ 70 %, précision des
couverts ≥ 90 %), puis celles dont le F1 est à moins de 0,01 du meilleur, puis la meilleure
précision sur les tickets traités sans humain. Les trois premières sont à 0,0013 près : à F1
égal, on départage par l'erreur qui coûte, un ticket mal routé sans humain. C=4 garde 94,1 % de
justesse sur les tickets traités seuls (contre 92,6 % et 92,2 %). La référence initiale (C=1)
était trop prudente : 39 % des tickets partaient chez un humain, sous l'objectif de 70 % de
couverture.

Le modèle retenu, mesuré une seule fois sur le test : F1 macro 0,868, couverture 78,4 %,
précision des couverts 94,2 % (section 2). L'écart avec la validation (0,862) est faible : le
choix n'a pas été ajusté à un jeu particulier.

Limite : ces écarts viennent d'un seul découpage ; une validation croisée dirait s'ils tiennent.

**Candidat écarté le 19/11/2026 : mots + caractères.** Une représentation de plus (n-grammes de 3 à
5 caractères, `char_wb`, ajoutés aux mots) est la piste classique pour un texte bruité. Mesurée
sur la même validation, elle n'améliore pas le F1 et dégrade la précision des tickets traités seuls :

| Représentation | C | F1 macro | Couverture à 0,60 | Précision des couverts | Durée |
|---|---|---|---|---|---|
| **mots (1,2), retenu** | **4** | **0,8620** | **76,6 %** | **94,1 %** | 31 s |
| mots + caractères | 2 | 0,8607 | 79,8 % | 93,0 % | 55 s |
| mots + caractères | 4 | 0,8616 | 83,2 % | 92,3 % | 69 s |
| mots + caractères | 8 | 0,8620 | 86,3 % | 91,4 % | 104 s |

La règle `choisir()` garde donc le modèle actuel, deux à trois fois plus rapide à entraîner.

**Sur-apprentissage mesuré.** F1 macro sur les 38 269 tickets d'entraînement : 0,979 ; sur les
9 568 tickets de test : 0,868. L'écart (0,11) est réel, mais régulariser davantage le fait payer
au test : C=1 donne 0,855 en validation, contre 0,862 pour C=4. Le plafond vient surtout des
étiquettes du dataset (`docs/limites.md`) : 83 % des tickets contenant « license » sont étiquetés
Access, si bien qu'une demande de licence part en Access avec une forte confiance.

### Par catégorie (jeu de test, C=4)

| Catégorie | Précision | Rappel | F1 | Tickets |
|---|---|---|---|---|
| Purchase | 0,944 | 0,895 | 0,919 | 493 |
| Storage | 0,896 | 0,915 | 0,906 | 555 |
| Access | 0,896 | 0,898 | 0,897 | 1 425 |
| HR Support | 0,888 | 0,863 | 0,875 | 2 183 |
| Internal Project | 0,836 | 0,903 | 0,869 | 424 |
| Hardware | 0,862 | 0,842 | 0,852 | 2 724 |
| Miscellaneous | 0,812 | 0,861 | 0,836 | 1 412 |
| Administrative rights | 0,770 | 0,810 | 0,790 | 352 |

**Lecture des erreurs.** Les confusions principales de la matrice : Hardware lu comme
Miscellaneous (133) ou HR Support (114), HR Support lu comme Hardware (127), Administrative
rights lu comme Hardware (50). Relues ticket par ticket, elles sont de deux natures :

- **des étiquettes discutables** : « outlook not synchronizing with mobile phone » ou
  « neon database restore request » sont étiquetés Administrative rights ; « servers patching
  reports » et « critical alert… status active » sont étiquetés Hardware. Le modèle hésite là
  où les techniciens qui ont annoté ont eux-mêmes hésité ;
- **des textes sans contenu** : « unwanted march pm unwanted hi received please needs done
  thank » (HR Support). Aucun mot ne désigne une catégorie : le seuil d'abstention est la
  bonne réponse, pas un meilleur modèle.

Administrative rights, la plus petite classe (352 tickets), est la plus faible.

## 2. Les seuils fixés au cadrage (docs/semaine1/1-descriptif.md, §1.8)

| Indicateur | Objectif | Mesuré | Atteint |
|---|---|---|---|
| F1 macro | ≥ 0,85 | 0,868 | ✅ |
| Couverture automatique (score ≥ 0,60) | ≥ 70 % | 78,4 % | ✅ |
| Précision sur les tickets couverts | ≥ 90 % | 94,2 % | ✅ |
| Qualification globale correcte | ≥ 80 % | 86,6 % | ✅ |
| Réponses VALIDE citant une source | 100 % | 100 % | ✅ |
| Bon runbook (jeu d'or de 20 tickets) | ≥ 90 % | 92,3 % (12/13) | ✅ |
| Latence p95 `/predict` / mission `/resolve` | < 100 ms | 2 ms / 66 ms | ✅ |

### Que vaut un score ? La calibration (jeu de test, 9 568 tickets)

Un score n'est pas une probabilité de bonne réponse tant qu'on ne l'a pas vérifié
(`calibration()` dans `src/evaluate.py`, relu dans `models/metrics.json`) :

| Tranche de score | Tickets | Score moyen | Justesse réelle |
|---|---|---|---|
| [0,0 ; 0,4[ | 488 | 0,34 | 43,4 % |
| [0,4 ; 0,6[ | 1 583 | 0,50 | 64,2 % |
| [0,6 ; 0,7[ | 847 | 0,65 | 79,6 % |
| [0,7 ; 0,8[ | 909 | 0,75 | 86,6 % |
| [0,8 ; 0,9[ | 1 182 | 0,85 | 92,8 % |
| [0,9 ; 1,0] | 4 559 | 0,97 | 98,8 % |

Le modèle est **sous-confiant** : dans chaque tranche, il a raison plus souvent que son score ne
l'annonce (c'est l'effet de `class_weight='balanced'`, qui tasse les probabilités). Deux
conséquences. Le seuil de 0,60 est prudent : les tickets juste au-dessus sont justes à 80 %.
Et sous le seuil, 64 % des tickets de la tranche 0,4-0,6 auraient été bien classés : c'est le
prix, assumé, de l'abstention. Un recalibrage (`CalibratedClassifierCV`) rendrait le score
lisible comme une probabilité ; il n'a pas été fait, le seuil ayant été fixé et mesuré sur ce
score-là.

### Le jeu d'or des tickets (`tests/jeu_or.csv`, 20 tickets)

12 justes, 5 abstentions, 3 erreurs franches **déclarées** (xfail strict), mesuré le 30/11/2026 :

| Ticket | Attendu | Obtenu | Pourquoi |
|---|---|---|---|
| need access to shared network drive folder permissions | Access | Storage (1,00) | « shared drive » est classé Storage dans le dataset |
| software license renewal request for visual studio | Purchase | Access (1,00) | « license » est classé Access (accès logiciel) |
| new employee onboarding setup hr support needed | HR Support | Internal Project (0,68) | le mot « onboarding » n'apparaît dans aucun ticket du dataset |

Le passage de C=1 à C=4 a échangé 3 abstentions contre 2 bonnes réponses et 1 erreur : c'est
le compromis couverture contre justesse, mesuré plutôt que supposé.

## 3. Le RAG (semaine 9)

17 requêtes (`tests/jeu_or_rag.csv`) : 14 dans le corpus dont 4 reformulées sans les mots du
runbook, et 3 hors corpus. Mesuré par `src/evaluer_rag.py`.

| | Dense seul | Hybride (α = 0,7) |
|---|---|---|
| Bon passage en tête | 14/14 | 14/14 |
| Bon passage parmi les 3 | 14/14 | 14/14 |
| Reformulées : bon passage en tête | 4/4 | 4/4 |
| Hors corpus refusées | 3/3 | 3/3 |
| Score minimal des bonnes réponses | 0,488 | 0,402 |
| Score maximal hors corpus | 0,210 | 0,147 |

**Une erreur corrigée en route.** Première version : les passages étaient encodés en entier,
alors qu'ils sont rédigés en français et que les tickets et le modèle d'embedding sont anglais.
Le classement restait juste (le filtre par catégorie le sauvait), mais les deux familles de scores
se chevauchaient (bonnes ≥ 0,135, hors corpus ≤ 0,143) : aucun seuil ne les séparait. Encoder la
ligne « Mots-clés (EN) » de chaque section a ouvert un écart net.

**Seuil.** 0,27, au milieu de l'écart hybride [0,147 ; 0,402]. On garde l'hybride : il abaisse
le pire score hors corpus de 0,21 à 0,15, ce qui rend le refus plus sûr ; l'écart total reste
comparable (0,26 contre 0,28). Le corpus est petit (27 passages) : le seuil devra être remesuré
à chaque ajout de runbooks.

## 4. La dérive (semaine 11)

Référence figée sur 2 000 tickets de test : 0,4 % de mots hors vocabulaire, confiance moyenne
0,798, abstention 22,8 %. Deux lots de 145 tickets, dont un où les 12 mots les plus fréquents
sont remplacés par des termes jamais vus :

| Lot | Hors vocabulaire (écart) | Confiance moyenne | Abstention | Alerte (seuil +0,03) |
|---|---|---|---|---|
| sain | 0,7 % (+0,003) | 0,769 | 26,9 % | non |
| dérivé | 13,7 % (+0,133) | 0,776 | 24,8 % | **oui** |

Le constat du cours se reproduit : sur le lot dérivé, la confiance est **plus haute** et
l'abstention **plus basse** que sur le lot sain. Un tableau de bord branché sur la confiance
afficherait du vert. L'alerte écoute donc le vocabulaire.

## 5. Les données (semaine 7)

Le CSV complet (14,6 Mo) est versionné par DVC sur le poste de l'équipe (pointeur
`data/all_tickets_processed_improved_v3.csv.dvc` de 126 octets, empreinte `a05aa13d…`, remote local). Cycle vérifié : `dvc add`, `dvc push`,
suppression du CSV, `dvc pull`, empreinte identique.

Mesuré sur un dépôt Git de test :

| Scénario | Lignes vues par Git | Avec DVC |
|---|---|---|
| ajouter un ticket | 1 | 2 lignes du pointeur (md5, taille) |
| régénérer le jeu (lignes réordonnées) | 47 585 ajoutées, 47 585 retirées | 2 lignes du pointeur |

Conclusion nuancée : pour ajouter quelques tickets, Git suffit ; dès que le jeu est régénéré
(nouvel export Kaggle, nettoyage), DVC évite de réécrire 14,6 Mo d'historique à chaque version.

*Choix de mise en œuvre :* le suivi DVC (pointeur et stockage) est resté sur le poste de
l'équipe, en mode `--no-scm` : le dépôt public ne contient ni le CSV ni son pointeur, seulement
l'échantillon de 120 tickets (`data/sample/`). Pour un travail à plusieurs postes, il faudrait
`dvc config core.no_scm false`, l'exception `!data/*.dvc` dans `.gitignore` et un stockage
distant partagé.

## Mesures L2 (tag `s2`)

Relevé à la fin de la semaine 2, pour mesurer la progression au tag `v1.0.0` (compte rendu, R3) :

| Mesure | Valeur au tag `s2` | Source |
|---|---|---|
| F1 macro (test, 9 568 tickets) | 0,868 | `models/metrics.json` |
| Couverture automatique (score ≥ 0,60) | 78,4 % | idem |
| Précision sur les tickets traités seuls | 94,2 % | idem |
| Jeu d'or (20 tickets) | 12 justes, 5 abstentions, 3 erreurs connues | `pytest tests/test_jeu_or.py -v` |
| Tests automatisés | pytest et Vitest verts dans la CI | `.github/workflows/ci.yml` |

## Progression entre le tag `s2` et le tag `v1.0.0`

Le modèle n'a pas changé entre les deux tags : ses mesures sont identiques (F1 macro 0,868,
couverture 78,4 %, précision des tickets traités seuls 94,2 %). Ce qui a progressé en semaine 3,
c'est ce que l'on sait mesurer et garantir autour de lui :

| Ajout de la semaine 3 | Mesure | Où |
|---|---|---|
| Cas limites testés (S3-1) | 8 tests : entrée vide, faite d'espaces ou trop longue, confiance faible, ticket non anglais, modèle absent | `tests/test_limites.py` |
| Évaluation du RAG (S3-2) | bon passage en tête 14/14, hors corpus refusé 3/3 | section 3, `src/evaluer_rag.py` |
| Surveillance de la dérive (S3-2) | alerte sur le lot dérivé, pas sur le lot sain | section 4, `src/evaluate.py` |
| Limites connues | relevées et reliées à leur test | `docs/limites.md` |
