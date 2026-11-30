# Recette par un faux client

Le faux client n'a jamais vu le dépôt : il travaille dans un dossier vide, avec un Python neuf
(3.11 ou plus), et ne suit que ce document. Toute question qu'il doit poser au binôme est un
défaut de documentation, à noter en C9. Le développeur a déjà fait sa propre vérification :
`python scripts/verifier_livrable.py` (rapport `docs/livrable-tp4.txt`).

## 1. Préparer l'environnement

```powershell
mkdir C:\client-incidents ; cd C:\client-incidents
python -m venv .venv ; .\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

## 2. Installer : une des trois façons

```powershell
# 1. depuis la release GitHub (dépôt public, ou lien fourni par le binôme)
pip install https://github.com/<compte>/<depot>/releases/download/v1.1.0/incidents_app-1.1.0-py3-none-any.whl
# 2. depuis le fichier reçu, posé dans le dossier (ne jamais renommer une roue)
pip install .\incidents_app-1.1.0-py3-none-any.whl
# 3. depuis l'étiquette Git : teste aussi l'archive source
pip install "git+https://github.com/<compte>/<depot>.git@v1.1.0"
```

La roue embarque le modèle : rien à entraîner. Elle installe aussi l'API, l'interface et la
recherche dans les runbooks (PyTorch inclus) : compter quelques minutes.

## 3. Fiche de recette

| N° | Vérification | Commande | Attendu | Obtenu | Conforme |
| --- | --- | --- | --- | --- | --- |
| C1 | Python 3.11 ou plus | `python --version` | 3.11, 3.12 ou 3.13 | | |
| C2 | Installation sans erreur | façon utilisée : ... | `Successfully installed incidents-app-1.1.0 ...` | | |
| C3 | Dépendances cohérentes | `pip check` | `No broken requirements found.` | | |
| C4 | Version annoncée | `incidents --version` | `incidents-app 1.1.0` | | |
| C5 | Ticket clair | `incidents predict "My account is locked after several failed login attempts"` | `"label": "Access"`, `"status": "VALIDE"` | | |
| C6 | Ticket ambigu, renvoyé à un humain | `incidents predict "What is the recipe for an apple pie"` | `"status": "A_VERIFIER"` | | |
| C7 | Import en Python | `python -c "from incidents_app.predict import predire; print(predire('My mailbox is full, quota exceeded'))"` | `'label': 'Storage'` et un score | | |
| C8 | Texte vide refusé proprement | `incidents predict " "` puis `echo $LASTEXITCODE` | `erreur : texte vide`, code 2, sans trace | | |
| C9 | Ce document suffit | questions posées au binôme : ... | aucune | | |
| C10 | Désinstallation propre | `pip uninstall -y incidents-app` puis `incidents` | commande introuvable | | |

Facultatif, si le client veut l'application complète : définir `JWT_SECRET` (48 caractères
aléatoires, voir `.env.example`), créer le premier compte avec
`incidents utilisateur creer <identifiant> --role admin` (mot de passe demandé sans écho), lancer
`incidents ui` (ouvre http://127.0.0.1:8000/) et se connecter avec ce compte.

## 3 bis. Interface web : parcours rejoué dans un vrai navigateur

`npm --prefix web run e2e` (API lancée, Edge ou Chrome installé ; `NAVIGATEUR=chrome` pour Chrome)
pilote le navigateur à travers toutes les fonctions et vérifie chaque résultat. Le client HTTP de
l'interface a aussi ses tests sans serveur : `npm --prefix web test` (13 tests : statuts 401, 403,
422, 429, 500, 503, API coupée, délai dépassé, lots de 500, textes refusés localement).

Essai du 19/11/2026 après l'ajout des comptes (Windows 11, Edge, API locale, comptes de recette
`recette.admin` et `recette.tech` dans un fichier séparé) : **29 vérifications sur 29**. Aux 20
parcours ci-dessous, dont la connexion par compte remplace la saisie d'une clé, s'ajoutent :
mot de passe faux (message unique, champ vidé), bouton « afficher le mot de passe », un `user` ne
voit pas l'Administration, palette Ctrl+K, et côté admin : liste des comptes, mot de passe trop
court refusé avant l'envoi, création d'un compte, impossible de se désactiver soi-même,
désactivation avec confirmation, connexion refusée au compte désactivé, blocage après 5 échecs.

Essai précédent (avant les comptes, connexion par clé) : **20 vérifications sur 20**.

| N° | Parcours | Attendu et obtenu |
| --- | --- | --- |
| W1 | Ouvrir http://127.0.0.1:8000/ | écran de clé, titre « incidentsIT » |
| W2 | Clé inventée | « Clé d'API absente ou invalide. » |
| W3 | Bonne clé client | écran Ticket |
| W4 | Lancer sans texte | « Décrivez l'incident avant de lancer… », aucun appel |
| W5 | Exemple « Compte bloqué » | Access, P2, « Résolu sans humain », source `Access.md > Compte verrouillé`, 5 agents, journal |
| W6 | Ctrl+Entrée sur « mailbox full » | Storage, résolu |
| W7 | Exemple « Imprimante » (confiance 0,56) | « À vérifier par un technicien » |
| W8 | Exemple « Injection » | la priorité P4 demandée dans le ticket n'est pas appliquée |
| W9 | Exemple « Hors sujet » puis correction | ticket confié à un humain ; correction enregistrée ; file des techniciens diminuée de 1 |
| W10 | API coupée pendant une mission | « API injoignable : lancez « incidents serve »… » |
| W11 | Lot : échantillon de 120 tickets | répartition, confiance, matrice, dérive ; CSV annoté de 121 lignes avec `categorie`, `confiance`, `statut` |
| W12 | Lot : CSV sans colonne `Document` | refus avec message |
| W13 | Lot : fichier `.txt` | « Déposez un fichier .csv. » |
| W14 | Procédures : « backup job failed last night », puis filtre Storage | passages avec leur source `.md` |
| W15 | Procédures : question hors corpus | « Aucune procédure ne dépasse le seuil… » |
| W16 | Supervision | latence p95, historique de la session (au moins 4 missions) |
| W17 | Modèle | « 7 sur 7 atteints », calibration, configuration retenue |
| W18 | Téléphone (390 px), cinq écrans | aucun défilement horizontal |
| W19 | Changer de clé (téléphone) | retour à l'écran de clé |
| W20 | Console du navigateur | aucune erreur JavaScript |

Défauts trouvés par cette recette et corrigés le même jour : pas de bouton « Changer de clé » sur
téléphone (W19), tableau « Par catégorie » plus large que l'écran (W18).

## 4. Installateur Windows (sans Python)

À faire dans la Windows Sandbox, ou sur un compte Windows sans Python
(`installateur/README.md` explique la construction) :

| N° | Vérification | Attendu | Obtenu | Conforme |
| --- | --- | --- | --- | --- |
| S1 | Double-cliquer `incidents-app-1.1.0-setup.exe` | assistant en français, pas de droits administrateur | | |
| S2 | Terminer, ouvrir un **nouveau** terminal | | | |
| S3 | `where python` | aucun résultat : le client n'a pas Python | | |
| S4 | `incidents --version` | `incidents-app 1.1.0` | | |
| S5 | `incidents predict "My laptop screen is flickering and the docking station does not detect the monitor"` | `"label": "Hardware"` | | |
| S6 | `incidents predict " "` puis `echo %ERRORLEVEL%` (cmd) | `erreur : texte vide`, code 2 | | |
| S7 | Menu Démarrer > incidents-app > Qualifier un ticket | un terminal qui affiche l'aide | | |
| S8 | Désinstaller depuis Paramètres > Applications | dossier supprimé ; `incidents` introuvable dans un nouveau terminal | | |

S3 est le point clé : il prouve que l'application n'utilise que son Python embarqué.

Nettoyage : `pip uninstall -y incidents-app`, `deactivate`, puis supprimer `C:\client-incidents`.
