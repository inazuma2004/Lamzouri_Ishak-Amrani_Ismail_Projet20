# Runbook Storage : Stockage et sauvegarde

Procédures génériques de dépannage, sans donnée personnelle. L'agent cite la section utilisée ; le technicien applique, l'agent n'exécute rien.

## Disque local plein

Mots-clés (EN) : disk full, low disk space, storage, c drive, free space, capacity

1. Lancer le Nettoyage de disque et vider les fichiers temporaires et la corbeille.
2. Identifier les dossiers volumineux (téléchargements, vidéos) avec un analyseur d'espace.
3. Déplacer les documents vers l'espace de stockage réseau ou cloud de l'entreprise.
4. Si le disque reste saturé, planifier un remplacement par un disque plus grand.

Escalade : équipe Infrastructure, sous 4 h ouvrées.

## Boîte aux lettres ou quota plein

Mots-clés (EN) : mailbox full, quota exceeded, mailbox size, onedrive, storage limit, archive

1. Vérifier la taille actuelle et le quota de la boîte ou de l'espace.
2. Activer l'archivage en ligne et vider les dossiers Éléments supprimés et Courrier indésirable.
3. Supprimer ou archiver les messages avec de grosses pièces jointes.
4. Une extension de quota se demande au responsable, avec justification.

Escalade : équipe Infrastructure, sous 4 h ouvrées.

## Sauvegarde échouée

Mots-clés (EN) : backup failed, backup error, restore, snapshot, job failed

1. Lire le journal du travail de sauvegarde pour identifier l'erreur exacte.
2. Vérifier l'espace disponible sur la cible et la connectivité réseau.
3. Relancer la sauvegarde manuellement et vérifier la restauration d'un fichier test.
4. Deux échecs consécutifs imposent une escalade : les données ne sont plus protégées.

Escalade : équipe Infrastructure, sous 4 h ouvrées.

## Lecteur réseau inaccessible

Mots-clés (EN) : shared drive, network drive, mapped drive, file share, folder not accessible, slow share

1. Vérifier que le poste est sur le réseau de l'entreprise (VPN si distant).
2. Reconnecter le lecteur réseau avec le chemin UNC complet.
3. Contrôler les droits de l'utilisateur sur le partage.
4. Si tous les utilisateurs sont touchés, vérifier l'état du serveur de fichiers.

Escalade : équipe Infrastructure, sous 4 h ouvrées.
