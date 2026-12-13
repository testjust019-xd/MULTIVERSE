# Plan de sortie — 18 décembre 2026

## Objectif

Préparer une version de MULTIVERSE présentable et testable pour le 18/12/2026, sans déclarer stable une plateforme ou un moteur qui n'a pas passé ses tests réels.

La cible produit reste ambitieuse : plateforme locale de jeu et de streaming, avec prise en charge PS3 via RPCS3 sur du matériel compatible. La compatibilité PS3 doit être annoncée par jeu et par configuration, jamais comme une garantie universelle.

## État constaté dans le dépôt au 13 décembre 2026

- Serveur FastAPI et WebSocket de jeu présents.
- Moteur Libretro présent pour NES, SNES, Game Boy et GBA.
- Bibliothèque locale et interface navigateur présentes.
- Tests unitaires Python présents.
- Workflow GitHub Actions ajouté pour compiler les sources Python et exécuter les tests unitaires sur push et pull request.
- Page d'accueil enrichie avec une présentation des plateformes et un état vide guidant l'ajout de jeux ; README corrigé pour refléter les fonctions réellement présentes.
- La V1 documentée ne couvre pas PS3.
- Un adaptateur RPCS3 détecte l’exécutable et valide les chemins de jeux PS3 ; un gestionnaire de processus et des routes API locales opt-in permettent maintenant le démarrage, le suivi et l’arrêt. Les tests du gestionnaire utilisent un processus simulé : aucun jeu PS3 réel n’a encore été validé.
- Le son avec un vrai cœur et un vrai jeu reste explicitement à valider dans la documentation de faisabilité.
- La manette réelle reste à tester.
- Un premier système Gaming XP local est ajouté : profil, niveau, XP global et statistiques par jeu. La V1 attribue 5 XP au lancement d'une session Libretro terminée et 1 XP par minute de session ; les intégrations RPCS3 et autres émulateurs devront être raccordées avant que le suivi couvre tous les moteurs.
- Catalogue de découverte initial ajouté avec de vrais titres, plateformes et descriptions ; il reste distinct de la bibliothèque locale et ne prétend pas lancer les jeux. L'illustration SteamGridDB est facultative et nécessite une clé API configurée côté serveur.
- Registre central élargi à 14 consoles Libretro (NES, SNES, Game Boy, Game Boy Color, GBA, PS1, PSP, N64, Mega Drive, Master System, Game Gear, Atari 2600, PC Engine, Dreamcast), avec extensions reconnues, cœurs candidats et détection via `GET /api/consoles`. Le chargement Libretro compare désormais l'extension du fichier aux formats annoncés par le cœur. La PS3 reste suivie séparément via RPCS3. Cette inscription n'est pas une validation de compatibilité.

## Ordre d'exécution

### P0 — Fiabiliser le socle existant
- Installer les dépendances dans un environnement propre.
- Exécuter toute la suite de tests.
- Corriger les erreurs bloquantes.
- Valider le parcours complet navigateur : bibliothèque, lancement, image, son, commandes, sauvegarde, chargement et arrêt.
- Tester au moins un vrai cœur et un jeu légal pour chaque console annoncée comme prise en charge.

### P1 — Préparer le moteur PS3
- Détecter RPCS3 et sa version sans le télécharger ni l'exécuter silencieusement.
- Valider le gestionnaire de processus avec les tests automatisés, puis sur une machine réelle équipée de RPCS3 ; compléter ensuite la journalisation et l’intégration vidéo/audio.
- Détecter les prérequis matériels et afficher clairement les limitations.
- Gérer séparément les fichiers de jeu et les données système fournis par l'utilisateur.
- Ne jamais distribuer de jeux, clés, firmware ou BIOS propriétaires.

### P2 — Validation PS3
Chaque titre testé reçoit un statut :
- **Vérifié** : démarre, joue de façon stable et passe le scénario de test défini sur la configuration indiquée.
- **Jouable** : fonctionne avec des limites connues.
- **Non pris en charge** : ne passe pas le scénario de test.

Une intégration RPCS3 ne suffit pas à déclarer la PS3 stable. Il faut une machine compatible, des titres de test légitimes et des sessions de jeu réelles.

### P3 — Préparation de publication
- Interface cohérente et états d'erreur compréhensibles.
- Configuration et installation documentées.
- Vérification des licences des dépendances et cœurs.
- Guide de démarrage, prérequis matériels et matrice de compatibilité.
- Tag de version uniquement après passage des critères de sortie.

## Réalité du calendrier

Il reste cinq jours calendaires avant le 18 décembre. Une version complète avec PS3 réellement stable ne peut pas être garantie à partir de l'état actuel du dépôt. Le travail doit prioriser les validations réelles et publier une matrice de compatibilité honnête plutôt qu'une promesse universelle.

## Règles de sécurité et de distribution

MULTIVERSE ne doit pas embarquer de ROMs, jeux commerciaux, BIOS, firmware ou clés propriétaires. L'utilisateur configure ses propres fichiers légalement obtenus. Les moteurs externes sont détectés et lancés avec consentement et paramètres visibles.


## Avancées consoles — travail en cours

- Registre central de 14 consoles Libretro : NES, SNES, Game Boy, Game Boy Color, GBA, PS1, PSP, Nintendo 64, Mega Drive, Master System, Game Gear, Atari 2600, PC Engine et Dreamcast.
- Bibliothèque et détection des cœurs alignées sur ce registre ; l'API `GET /api/consoles` expose leur état de détection.
- Au chargement, le moteur Libretro compare l'extension du jeu aux formats annoncés par le cœur lorsqu'ils sont disponibles. Cette vérification ne remplace pas un test réel du jeu.
- Interface PS3/RPCS3 ajoutée : état de l'installation, commandes locales de lancement et d'arrêt. Le lancement est désactivé par défaut et doit être activé explicitement sur le serveur local avec `MV_ENABLE_PS3_LAUNCH=1`.
- Le lancement PS3 ouvre le jeu dans RPCS3 sur le PC. Le streaming de l'image et du son RPCS3 vers le navigateur reste à développer.
- Aucun nouveau parcours de jeu réel n'a été déclaré validé. Les tests restent reportés à la phase finale du projet.
