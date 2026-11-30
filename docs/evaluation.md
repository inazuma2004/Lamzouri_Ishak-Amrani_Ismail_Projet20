# Évaluation : ce qui a été mesuré, comment, et ce qu'on en conclut

Toutes les valeurs ci-dessous sont relues dans `models/metrics.json` (versionné, relu par la CI
dans `tests/test_metriques.py`). Première mesure (semaine 2) : le modèle et le jeu d'or. Le RAG, les seuils métier complets et la
dérive sont ajoutés au push S3-2. Elles se régénèrent en deux commandes :

```powershell
python src/train.py --csv data/all_tickets_processed_improved_v3.csv --C 4   # modèle + F1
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


## 2. Premier contrôle : le jeu d'or (semaine 2)

### Le jeu d'or des tickets (`tests/jeu_or.csv`, 20 tickets)

12 justes, 5 abstentions, 3 erreurs franches **déclarées** (xfail strict), mesuré le 30/11/2026 :

| Ticket | Attendu | Obtenu | Pourquoi |
|---|---|---|---|
| need access to shared network drive folder permissions | Access | Storage (1,00) | « shared drive » est classé Storage dans le dataset |
| software license renewal request for visual studio | Purchase | Access (1,00) | « license » est classé Access (accès logiciel) |
| new employee onboarding setup hr support needed | HR Support | Internal Project (0,68) | le mot « onboarding » n'apparaît dans aucun ticket du dataset |

Le passage de C=1 à C=4 a échangé 3 abstentions contre 2 bonnes réponses et 1 erreur : c'est
le compromis couverture contre justesse, mesuré plutôt que supposé.

Vérification : `pytest tests/test_jeu_or.py -v` (les 3 erreurs connues sont marquées `xfail` strict :
si le modèle se met à les réussir, le test échoue et signale qu'il faut retirer la marque).

## Mesures L2 (tag `s2`)

Relevé à la fin de la semaine 2, pour mesurer la progression au tag `v1.0.0` (compte rendu, R3) :

| Mesure | Valeur au tag `s2` | Source |
|---|---|---|
| F1 macro (test, 9 568 tickets) | 0,868 | `models/metrics.json` |
| Couverture automatique (score ≥ 0,60) | 78,4 % | idem |
| Précision sur les tickets traités seuls | 94,2 % | idem |
| Jeu d'or (20 tickets) | 12 justes, 5 abstentions, 3 erreurs connues | `pytest tests/test_jeu_or.py -v` |
| Tests automatisés | pytest et Vitest verts dans la CI | `.github/workflows/ci.yml` |
