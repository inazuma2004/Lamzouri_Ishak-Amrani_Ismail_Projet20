# Runbooks IT — Base de connaissances Mini-RAG

Ce dossier contient les procédures de dépannage (runbooks) par catégorie d'incident IT.
Chaque fichier Markdown correspond à une catégorie exacte du modèle ML de classification :

| Fichier | Catégorie ML | Contenu |
|---------|--------------|---------|
| `Hardware.md` | Hardware | Écran, clavier, imprimante, périphériques |
| `Access.md` | Access | VPN, mot de passe, compte verrouillé, authentification |
| `Storage.md` | Storage | Disque plein, quota, sauvegarde, stockage réseau |
| `Purchase.md` | Purchase | Licence logicielle, poste de travail, achat matériel |
| `HR Support.md` | HR Support | Congés, onboarding, droits administratifs RH |
| `Internal Project.md` | Internal Project | Suivi de projet, jalon, reporting interne |
| `Miscellaneous.md` | Miscellaneous | Demandes diverses non classées ailleurs |
| `Administrative rights.md` | Administrative rights | Élévation de privilèges, installation de logiciels |

## Méthode d'indexation (Mini-RAG)

Chaque runbook est découpé par section `##` : une section = une panne = un passage citable
(« Access.md > Compte verrouillé »). La ligne « Mots-clés (EN) » de chaque section est ce qui est
encodé pour la recherche, car les tickets et le modèle d'embedding sont anglais ; le texte rendu
reste la procédure française complète. L'index (ChromaDB, `chroma_db/`) se reconstruit seul
quand un runbook change (empreinte du contenu) ou avec `incidents index`.

Après tout ajout ou modification de runbook, remesurer le seuil : `python src/evaluer_rag.py`.

## Règles

- Les runbooks sont des **documents source citables** (approche RAG, pas de génératif seul).
- L'agent cite toujours la source du runbook utilisé.
- Aucun donnée personnelle réelle (RGPD, loi 09-08) : uniquement des procédures génériques.
