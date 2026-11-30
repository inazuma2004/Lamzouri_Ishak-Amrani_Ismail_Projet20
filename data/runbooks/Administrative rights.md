# Runbook Administrative rights : Droits d'administration

Procédures génériques de dépannage, sans donnée personnelle. L'agent cite la section utilisée ; le technicien applique, l'agent n'exécute rien.

## Installation d'un logiciel

Mots-clés (EN) : install software, admin rights, installation blocked, requires administrator, setup

1. Vérifier que le logiciel figure au catalogue approuvé.
2. Proposer l'installation depuis le portail libre-service, sans droits d'administration.
3. À défaut, un technicien installe le logiciel lui-même ; l'utilisateur ne reçoit pas les droits.
4. Tracer l'installation dans le ticket.

Escalade : équipe Sécurité, sous 1 jour ouvré.

## Élévation temporaire de privilèges

Mots-clés (EN) : elevated privileges, local admin, administrator access, temporary rights, privilege

1. Recueillir la justification et la durée nécessaire.
2. Obtenir l'accord écrit du manager et de la sécurité.
3. Accorder des droits limités dans le temps (24 h maximum), jamais permanents.
4. Vérifier le retrait automatique des droits à l'échéance.

Escalade : équipe Sécurité, sous 1 jour ouvré.

## Configuration système bloquée

Mots-clés (EN) : group policy, gpo, registry, control panel, system settings, blocked by policy

1. Identifier la stratégie de groupe qui bloque le réglage.
2. Vérifier si une exception est prévue pour ce profil d'utilisateur.
3. Faire modifier la configuration par un technicien plutôt que d'accorder des droits.
4. Documenter toute exception accordée.

Escalade : équipe Sécurité, sous 1 jour ouvré.
