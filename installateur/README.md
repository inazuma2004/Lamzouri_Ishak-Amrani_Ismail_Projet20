# Installateur Windows (`setup.exe`)

La roue s'installe avec `pip` : elle suppose Python sur le poste. L'installateur supprime ce
prérequis : il contient son propre Python (le *Python embarqué* officiel), la roue, ses
dépendances et le modèle d'embedding des runbooks. Chez le client, rien n'est téléchargé ; la
commande `incidents` est disponible dans tout nouveau terminal.

| Fichier | Rôle |
| --- | --- |
| `build_installateur.ps1` | construit `build\app`, le vérifie comme un client, puis compile |
| `incidents-app.iss` | script Inno Setup : dossier, PATH, menu Démarrer, désinstallation |
| `incidents.cmd` | lanceur : appelle le Python embarqué de son propre dossier |
| `LISEZMOI.txt` | mode d'emploi copié dans le dossier installé |

## Construire

Une fois : `winget install JRSoftware.InnoSetup`. Puis, à la racine, l'environnement qui a
entraîné le modèle étant activé :

```powershell
npm --prefix web ci ; npm --prefix web run build   # interface web, embarquée dans la roue
python scripts/preparer_roue.py ; python -m build
powershell -ExecutionPolicy Bypass -File installateur\build_installateur.ps1
# sans Inno Setup : préparer et vérifier build\app seulement
powershell -ExecutionPolicy Bypass -File installateur\build_installateur.ps1 -SansCompilation
```

Le script s'arrête à la première erreur. Il impose les versions de `pip freeze` comme
contraintes (le `.joblib` est relu par les versions qui l'ont écrit) et vérifie, depuis un
dossier hors du dépôt : `incidents --version`, une prédiction, le refus d'un texte vide (code 2),
une mission complète hors ligne avec sa procédure citée, l'interface web servie par l'API
installée (`incidents serve`, page `/`), et l'égalité des versions de
scikit-learn, numpy et joblib avec l'entraînement.

Sortie : `installateur\Output\incidents-app-1.1.0-setup.exe`. Il se publie comme fichier joint
de la release GitHub, avec son empreinte SHA-256 (affichée en fin de construction), jamais dans
le dépôt (`installateur/build/` et `installateur/Output/` sont dans `.gitignore`).

## Chez le client

Installation pour l'utilisateur courant, sans droits administrateur, dans
`%LOCALAPPDATA%\Programs\incidents-app` ; ajout au PATH de l'utilisateur (case cochée par
défaut) ; menu Démarrer : « Qualifier un ticket », « Lisez-moi », « Désinstaller » ; une version
plus récente remplace l'ancienne (identifiant `AppId` fixe). L'index des runbooks s'écrit dans
`%USERPROFILE%\.incidents-app`, pas dans le dossier d'installation.

La recette (S1 à S8, dans une Windows Sandbox sans Python) est dans `docs/recette_client.md`.
L'installateur n'est pas signé : Windows SmartScreen demande « Informations complémentaires >
Exécuter quand même » ; l'empreinte publiée permet de vérifier le fichier (`Get-FileHash`).

## Reconstruction du 19/11/2026 (interface React)

`buildpp` de 1 463 Mo, installateur de 320 Mo (Streamlit et Plotly ne sont plus embarqués) ;
les six vérifications du script passent, dont « interface web servie par l'API installée ».
SHA-256 : `8199B0F1087C5D87583A678B78BD9F803A154CEDE6317AE60842A72B5A998798`. L'installation
silencieuse ci-dessous n'a pas été rejouée avec cette version.

## Essai du 16/11/2026 (poste de développement, Windows 11, version avec Streamlit)

Construction : `build\app` de 1 710 Mo, installateur de 364 Mo ; les cinq vérifications du
script passent. Installation silencieuse pour l'utilisateur courant
(`/VERYSILENT /CURRENTUSER`, code 0), puis, dans un terminal dont le PATH ne contient que
`C:\Windows\system32`, `C:\Windows` et le dossier installé (aucun Python) :

| N° | Obtenu | Conforme |
| --- | --- | --- |
| S3 | `where python` : aucun résultat | oui |
| S4 | `incidents-app 1.1.0` | oui |
| S5 | `"label": "Hardware"`, 0,985, `VALIDE` | oui |
| S6 | `erreur : texte vide`, code 2 | oui |
| mission | `Access (99%) · P2 · VALIDE`, `Source : Access.md > Compte verrouillé`, hors ligne | oui |
| S8 | désinstallation silencieuse, code 0 : dossier supprimé, PATH identique à celui d'avant | oui |

Non vérifié : une vraie machine vierge ou la Windows Sandbox (le poste a Python, masqué ici par
le PATH), l'assistant graphique (S1, S7) et l'avertissement SmartScreen.
