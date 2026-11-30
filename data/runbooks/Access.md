# Runbook Access : Accès et authentification

Procédures génériques de dépannage, sans donnée personnelle. L'agent cite la section utilisée ; le technicien applique, l'agent n'exécute rien.

## Connexion VPN impossible

Mots-clés (EN) : vpn, remote access, tunnel, connection failed, cannot connect, timeout, certificate

1. Vérifier que le client VPN est à jour et que le poste a accès à Internet.
2. Contrôler la validité du certificat machine et la date système du poste.
3. Tester la connexion depuis un autre réseau (partage de connexion) pour exclure un blocage local.
4. Consulter le journal du client VPN : une erreur 403 ou 691 indique un problème d'identifiants, pas de réseau.

Escalade : équipe Identité et sécurité, sous 4 h ouvrées.

## Mot de passe expiré ou oublié

Mots-clés (EN) : password, expired, expire, reset, forgot, change password, ctrl alt delete

1. Vérifier l'identité du demandeur (matricule et manager) avant toute réinitialisation.
2. Réinitialiser le mot de passe dans l'annuaire avec un mot de passe temporaire à changer à la première connexion.
3. Rappeler la procédure de changement : Ctrl+Alt+Suppr puis « Modifier un mot de passe ».
4. Après changement, déconnecter les sessions ouvertes (messagerie mobile, VPN) qui gardent l'ancien mot de passe.

Escalade : équipe Identité et sécurité, sous 4 h ouvrées.

## Compte verrouillé

Mots-clés (EN) : account locked, lockout, failed login attempts, blocked account, unlock

1. Rechercher le compte dans l'annuaire et confirmer l'état « verrouillé ».
2. Identifier la source des tentatives échouées (téléphone, lecteur réseau mappé, tâche planifiée).
3. Déverrouiller le compte, puis supprimer les identifiants mémorisés obsolètes dans le Gestionnaire d'identifiants.
4. Si le verrouillage revient dans l'heure, suspecter une tentative d'intrusion et escalader.

Escalade : équipe Identité et sécurité, sous 4 h ouvrées.

## Accès refusé à une application ou un partage

Mots-clés (EN) : access denied, permission, shared folder, confluence, application access, rights, group membership

1. Vérifier que l'accès demandé est validé par le responsable de la ressource.
2. Ajouter l'utilisateur au groupe de sécurité de la ressource, jamais en droits nominatifs.
3. Demander à l'utilisateur de se déconnecter puis se reconnecter pour recharger ses groupes.
4. Tracer la demande et l'approbation dans le ticket.

Escalade : équipe Identité et sécurité, sous 4 h ouvrées.
