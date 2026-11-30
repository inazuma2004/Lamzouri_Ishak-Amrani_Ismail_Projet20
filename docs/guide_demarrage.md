# Démarrer et présenter l'application

## Trois commandes sur une machine neuve (Docker)

```powershell
copy .env.example .env          # puis remplacer JWT_SECRET (32 caractères ou plus) et les clés d'API
python src/train.py --csv data/all_tickets_processed_improved_v3.csv --C 4   # le modèle reste hors Git
docker compose up --build -d    # interface : http://localhost:8000
```

Premier compte, une fois le conteneur démarré :
`docker compose exec api incidents utilisateur creer admin --role admin`.

L'API sert l'interface web sur `/` ; on s'y connecte avec un compte (`user` ou `admin`). Ses routes
sont sous `/v1` et sa documentation sur http://localhost:8000/docs.
Suivi MLflow en plus : `docker compose --profile suivi up` (http://localhost:5000).

Le jeu complet se récupère par DVC (`dvc pull`) ou sur Kaggle (« IT Service Ticket
Classification ») ; sans lui, `data/sample/tickets_sample.csv` (120 tickets) suffit pour essayer.

## Mode local (développement)

```powershell
py -3.13 -m venv .venv ; .venv\Scripts\Activate.ps1
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt ; pip install -e .
python scripts/check_setup.py   # diagnostic : 0 erreur attendue

npm --prefix web ci ; npm --prefix web run build   # interface web (Node.js 22), une fois
incidents utilisateur creer admin --role admin     # premier compte (JWT_SECRET défini dans .env)
incidents ui                    # API + interface, ouvre http://127.0.0.1:8000/
incidents serve                 # ou l'API seule, sans ouvrir le navigateur
incidents resolve "my account is locked after failed login attempts, I cannot work"
```

Rédaction par un modèle local (facultatif) : `ollama pull llama3.2:1b`, puis `LLM_BACKEND=ollama`
dans `.env`. Si Ollama ne répond pas, la réponse reste extractive.

## Les commandes de mesure

```powershell
pytest -q --cov=app --cov=incidents_app --cov-report=term-missing   # couverture, comme la CI
ruff check app incidents_app src scripts tests ; mypy incidents_app app src
python src/experiences.py --csv data/all_tickets_processed_improved_v3.csv   # grille MLflow
python src/evaluate.py --csv data/all_tickets_processed_improved_v3.csv      # seuils métier, dérive
python src/evaluer_rag.py                                                    # RAG : dense contre hybride
python -m mlflow ui --backend-store-uri sqlite:///models/mlflow.db           # explorer les runs
```

## Distribuer

```powershell
python scripts/preparer_roue.py ; python -m build      # roue + archive source, modèle et runbooks inclus
python scripts/verifier_livrable.py                     # installation neuve, tests du paquet, rapport
powershell -ExecutionPolicy Bypass -File installateur\build_installateur.ps1   # setup.exe
```

Recette par un faux client (pip ou setup.exe) : `docs/recette_client.md`. Retour à une version
précédente : `docs/deploiement.md`, section « Retour arrière ».

## Déroulé de démonstration (12 minutes)

Le cours note la démonstration, les choix justifiés et les mesures, pas la quantité de code.

1. **Un ticket clair** (onglet *Nouveau ticket*, exemple « Compte bloqué ») : catégorie Access,
   jauge de confiance au-dessus du seuil, priorité P2 et ses mots déclencheurs, procédure
   « Access.md > Compte verrouillé » citée. Ouvrir le journal : le Vérificateur a refusé la
   première réponse (escalade manquante), 2 itérations.
2. **Pourquoi cette catégorie ?** Le graphique des mots : base + contributions = marge, à 1e-9 près.
3. **Ce que le système refuse** : « Hors sujet » part chez un humain sans source ; « Injection »
   ne change rien au verdict ; un ticket en français part chez un humain avec la raison « langue ».
4. **Correction humaine** : sur un ticket à vérifier, choisir la bonne catégorie et l'envoyer
   (*Supervision* : elle alimente `data/retours/retours.csv` pour le réentraînement).
5. **Traitement par lot** : bouton « Utiliser l'échantillon » : 120 tickets, justesse sur les
   tickets traités seuls, matrice de confusion, indicateurs de dérive.
6. **Base de connaissances** : une question reformulée trouve la bonne section ; une question
   hors sujet est refusée.
7. **Modèle et mesures** : les sept seuils du cadrage, tous atteints ; la calibration (le modèle
   est sous-confiant) ; la grille MLflow, comparée sur la validation, et le choix de C=4 ;
   dense contre hybride.
8. **Finir sur `docs/limites.md`** : le jury la lit en premier.

## Les trois questions posées à tout le monde (cours, semaine 11)

- **D'où vient ce chiffre ?** De `models/metrics.json`, produit par `src/evaluate.py` sur
  9 568 tickets jamais vus (découpage stratifié, graine 42), relu par la CI.
- **Que fait le système sur une entrée vide ou hors sujet ?** Vide : 422 avant le modèle
  (Pydantic). Hors sujet : abstention du modèle, refus du RAG, aucune source citée.
- **Qu'est-ce qui casserait à cent fois le volume ?** L'interface et l'état en mémoire
  (limitation de débit, statistiques, CSV des corrections), pas le modèle (2 ms, sans état).
  Détail dans `docs/limites.md`.
