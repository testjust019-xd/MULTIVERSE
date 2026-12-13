# MULTIVERSE

**MULTIVERSE** est une plateforme locale de jeu accessible depuis un navigateur. Le serveur tourne sur ton PC et diffuse l'image et le son vers l'interface web.

> **État : développement actif — objectif de publication : 18 décembre 2026.** Les fonctions et consoles sont annoncées selon leur niveau réel de validation.

## Plateformes

| Plateforme | Moteur | État |
|---|---|---|
| NES | Libretro | Moteur intégré ; parcours réel à revalider |
| SNES | Libretro | Moteur intégré ; tests réels à compléter |
| Game Boy / Game Boy Color | Libretro | Moteur intégré ; parcours réel à revalider |
| Game Boy Advance | Libretro | Moteur intégré ; parcours réel à revalider |
| PlayStation 3 | RPCS3 | Détection, validation de cible et lancement local opt-in ; aucun titre déclaré vérifié |\n| 33 systèmes rétro | Libretro | Registre central ; état réel dépend du cœur installé |\n| PS2, GameCube, Wii, Xbox, Xbox 360, PS Vita / PS TV | Moteurs externes | Détection et lancement local opt-in ; compatibilité à valider |
| Wii U, Switch, Saturn, etc. | Moteurs externes | Répertoriés ; intégrations à réaliser |

L'intégration RPCS3 ne signifie pas que les jeux PS3 fonctionnent déjà de façon stable. La compatibilité sera publiée titre par titre et selon le matériel testé.

## Fonctions présentes

- Serveur FastAPI et lecteur navigateur via WebSocket.
- Registre central de 33 systèmes Libretro et 24 plateformes externes planifiées, détection des cœurs Libretro installés, contrôle des extensions annoncées par chaque cœur au chargement et bibliothèque locale multi-extensions (NES, SNES, Game Boy, GBA, PS1, PSP, N64, Sega, Atari, PC Engine, Dreamcast).\n- Route `GET /api/consoles` : moteurs Libretro détectés, plateformes externes listées séparément et PS3 via RPCS3. Les plateformes externes ne sont pas présentées comme jouables.
- Catalogue de découverte de jeux réels, séparé de la bibliothèque installée ; les fiches catalogue ne promettent pas le lancement.
- Moteur Libretro avec gestion de l'image, du clavier, de la manette et des états de sauvegarde.
- Rapport matériel via GET /api/system.
- Détection RPCS3, validation des chemins de démarrage PS3 et gestion contrôlée de son processus.
- Détection et lancement local opt-in de Dolphin (GameCube/Wii), PCSX2 (PS2), xemu (Xbox) et Xenia (Xbox 360), avec validation des formats et arrêt contrôlé ; lancement réseau interdit et activation désactivée par défaut.
- API PS3 locale désactivée par défaut : GET /api/ps3/status, POST /api/ps3/launch, POST /api/ps3/stop.
- Intégration continue GitHub Actions pour compilation Python et tests unitaires.

## Démarrage

À la racine du dépôt :

    python -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    cd core
    uvicorn app.main:app --reload

Ouvre ensuite http://127.0.0.1:8000.

Place tes propres fichiers de jeux dans games/ et les cœurs Libretro compatibles `*_libretro.so` dans cores/. Les extensions reconnues sont centralisées dans `core/app/consoles.py`. Les BIOS requis doivent être fournis séparément par l'utilisateur.

## Configuration PS3

RPCS3 doit être installé séparément. Le lancement depuis MULTIVERSE est désactivé par défaut et limité aux requêtes locales. Pour l'activer explicitement dans ton environnement :

    export MV_ENABLE_PS3_LAUNCH=1

Ne publie pas le serveur sur un réseau avec cette option activée. MULTIVERSE ne fournit ni jeux, ni BIOS, ni firmware, ni clés propriétaires.

## Tests

    cd core
    python -m unittest discover -s tests -v

Le workflow GitHub Actions exécute aussi la compilation Python et les tests sur les pushes et les pull requests. Un test automatisé simulant RPCS3 ne prouve pas qu'un jeu PS3 démarre réellement.

Guide Codespaces : docs/CODESPACES-TESTS.md.

## Documents du projet

- Registre et état des consoles : docs/CONSOLES.md\n- Plan de sortie du 18 décembre : docs/RELEASE-PLAN-2026-12-18.md
- Architecture : docs/ARCHITECTURE.md
- Périmètre V1 : docs/V1.md
- Fonctions envisagées pour V2 : docs/V2-LIST.md

## Critères de publication

Une plateforme n'est annoncée comme prise en charge qu'après des essais adaptés. Pour chaque console : démarrage, image, audio, commandes, sauvegarde et stabilité. Pour la PS3, il faut en plus une machine compatible RPCS3 et des titres de test légitimement obtenus.

La version finale ne sera taguée qu'après vérification des tests automatisés, des essais pratiques et des licences des dépendances.

## Catalogue et pochettes

Le catalogue éditorial est servi par `GET /api/catalog` et reste distinct des jeux réellement présents dans `games/`. Les fiches catalogue indiquent les plateformes annoncées et ne sont jamais marquées comme installées ou jouables automatiquement. Pour récupérer des illustrations communautaires depuis SteamGridDB, configure une clé API côté serveur dans `MV_STEAMGRIDDB_API_KEY`. La clé ne doit jamais être publiée dans le dépôt. Sans clé ou si le service est indisponible, MULTIVERSE affiche le titre du jeu dans un visuel de remplacement. Les illustrations communautaires ne sont pas garanties officielles.

## Gaming XP

MULTIVERSE conserve localement la progression du joueur dans `data/progress.sqlite3` (modifiable avec `MV_PROGRESS_DB`). Le profil affiche le niveau, les XP cumulés, les jeux joués, les sessions et le temps de jeu. Chaque session Libretro démarrée rapporte 5 XP, puis 1 XP par minute écoulée. Les routes `GET /api/profile` et `GET /api/progress` exposent ces statistiques à l'interface locale. Ce premier raccordement concerne les sessions Libretro dans le navigateur ; RPCS3 et les autres moteurs seront connectés au même système dans leurs intégrations respectives.
