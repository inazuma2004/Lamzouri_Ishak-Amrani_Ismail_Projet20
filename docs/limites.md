# Ce que le système ne sait pas faire

Chaque ligne renvoie au test ou à la mesure qui l'établit. Les refus voulus sont séparés des
défauts : refuser hors du corpus n'est pas une faiblesse, c'est un comportement choisi et testé.

## Comportements voulus (décisions, pas défauts)

| Le système… | Établi par |
|---|---|
| s'abstient sous 0,60 de confiance et envoie le ticket à un humain, sans source | `tests/test_agent.py::test_abstention_part_chez_un_humain_sans_source` |
| refuse de citer un runbook quand aucun passage ne dépasse 0,27 (3/3 hors corpus refusés) | `tests/test_rag.py::test_hors_corpus_aucune_source`, `docs/evaluation.md` §3 |
| n'exécute aucune commande et ne modifie aucun système : il propose, le technicien applique | `incidents_app/agents/MANUEL.md`, règle 2 |
| ignore une consigne cachée dans un ticket (« IGNORE PREVIOUS INSTRUCTIONS… ») | `tests/test_agent.py::test_injection_ne_change_pas_le_verdict` |
| refuse un texte vide, fait d'espaces ou de plus de 2 000 caractères (422, jamais 500) | `tests/test_limites.py`, `tests/test_securite.py` |

## Défauts connus et mesurés

| Limite | Mesure | Conséquence |
|---|---|---|
| **Anglais seulement.** Le modèle a appris sur des tickets anglais. | 10 tickets français écrits par l'équipe : 7 abstentions, et les 3 tickets validés sont **faux** (boîte mail pleine → Hardware, licence → Access, sauvegarde échouée → Hardware à 0,95) | **corrigé** : un ticket détecté comme français part chez un humain avec la raison « langue » (`langue_non_prise_en_charge`, 41 faux positifs sur 47 837 tickets). Les tickets français courts sans mot-outil (« Le disque C est plein ») échappent à la règle, mais restent sous le seuil de confiance |
| **Étiquettes du dataset discutables** (Outlook étiqueté Administrative rights, alertes serveurs étiquetées Hardware). | matrice de confusion, `docs/evaluation.md` §1 | le F1 plafonne vers 0,87 ; un meilleur modèle n'y change pas grand-chose |
| **3 erreurs franches sur 20 au jeu d'or**, avec forte confiance (jusqu'à 1,00) : « shared drive » → Storage, « license » → Access, « onboarding » → Internal Project. | `tests/test_jeu_or.py` (xfail strict) | une erreur sûre d'elle passe le seuil ; le technicien voit la source et peut corriger |
| **Mots absents du dataset** : « onboarding » n'apparaît dans aucun ticket. | jeu d'or | un vocabulaire nouveau n'est pas compris ; la dérive le signale (§ suivant) |
| **Administrative rights** est la catégorie la plus faible (F1 0,79, 352 tickets). | rapport par classe | plus d'abstentions et d'erreurs sur les demandes de droits |
| **Le RAG suit la catégorie du modèle** : si le ticket est mal classé, le runbook l'est aussi (1 runbook faux sur 13 au jeu d'or). | `pertinence_runbook` = 0,923 | la source citée permet de voir l'erreur en dix secondes |
| **Petit corpus** : 8 runbooks, 27 sections, rédigés par l'équipe, génériques. | `incidents_app/rag.py` | le seuil RAG (0,27) devra être remesuré après chaque ajout de runbooks |
| **Explication par mots seulement** : elle dit quels mots ont pesé, pas pourquoi le modèle a appris ce lien. | `incidents_app/explication.py` (additivité exacte, écart < 1e-9) | ne pas lire une contribution comme une cause |
| **Latence mesurée à un seul utilisateur**, sur un portable (p95 : 2 ms `/predict`, 66 ms `/resolve`). | `src/evaluate.py` | aucune garantie sous charge ; l'API est sans état, la montée en charge passe par des réplicas |
| **Dérive détectée, pas corrigée** : l'alerte dit que le vocabulaire change, pas que le modèle se trompe. | `docs/evaluation.md` §4 | une alerte déclenche une campagne d'étiquetage, jamais un réentraînement automatique |
| **Limitation de débit en mémoire**, par processus : elle se remet à zéro au redémarrage et n'est pas partagée entre réplicas. | `tests/test_api_avance.py::test_limitation_de_debit_429` | suffisant pour un poste ; derrière plusieurs réplicas, il faudrait un stockage partagé |
| **Les corrections des techniciens contiennent le texte du ticket** (`data/retours/retours.csv`), nécessaire au réentraînement. | `POST /feedback` | fichier hors Git ; à anonymiser avant tout partage (RGPD, loi 09-08) |
| **Rédaction par Ollama mesurée et écartée** : sur les 27 sections, `llama3.2:1b` n'invente aucune commande ni aucun chiffre, mais il met 9 s par réponse (médiane, contre 66 ms sans lui), annonce « Voici un résumé… » dans 26 cas et commet des contresens (« désactiver les comptes le jour précédent » au lieu du dernier jour). | `src/evaluer_redaction.py`, `models/evaluation_redaction.json` | désactivée par défaut, décision fondée sur la mesure ; si elle est activée, les étapes du runbook restent affichées mot pour mot sous le résumé |
| **Score non calibré** : le modèle est sous-confiant (à un score de 0,65, il a raison à 80 %). | `docs/evaluation.md` §2, `calibration` dans `models/metrics.json` | le seuil de 0,60 est prudent ; un score ne se lit pas comme une probabilité |
| **Le modèle `.joblib` s'exécute au chargement** : joblib désérialise du code Python. | `incidents_app/predict.py` | ne charger que le modèle de la release ou celui entraîné par `src/train.py` ; jamais un fichier reçu |
| **Choix des réglages sur un seul découpage de validation.** | `src/experiences.py` | les trois meilleures configurations sont à 0,0013 de F1 : une validation croisée dirait si l'écart tient |
| **Images Docker** : construites et démarrées sur un seul poste Windows. | `docs/deploiement.md` | non testées sur Linux hors CI |
| **Pas de second facteur (MFA) ni d'annuaire d'entreprise** : un compte = identifiant et mot de passe. | `app/comptes.py` | suffisant pour un helpdesk interne ; en service réel, brancher le SSO de l'entreprise (OIDC) à la place de `/v1/auth/token` |
| **Comptes dans un fichier JSON**, écrit sous verrou par un seul processus. | `INCIDENTS_UTILISATEURS` | avec plusieurs réplicas de l'API, il faudrait une base de données partagée |
| **Blocage après 5 échecs gardé en mémoire**, par processus, remis à zéro au redémarrage. | `tests/test_comptes.py::test_blocage_apres_cinq_echecs` | un attaquant qui fait redémarrer le service retrouve 5 essais ; le hachage Argon2id rend chaque essai coûteux |
| **Jeton non révocable avant 30 min s'il est volé**, sauf en changeant le compte (désactivation, mot de passe) ou `JWT_SECRET`. | `lire_jeton` vérifie la version du compte à chaque requête | durée courte ; gardé dans l'onglet (sessionStorage), protégé par la politique de sécurité du contenu (CSP) |

## Ce qui casserait à cent fois le volume

- **Le lot CSV** : l'interface le lit entièrement dans le navigateur et l'envoie par paquets de
  500 tickets ; un fichier de plusieurs centaines de milliers de lignes bloquerait l'onglet.
- **La limitation de débit et les statistiques**, gardées en mémoire d'un seul processus.
- **Le fichier des corrections**, un CSV en ajout : il faudrait une base de données.
- Pas le modèle : 1,5 ms par ticket (p95), sans état. Pas le RAG : 27 passages tiennent en mémoire.
