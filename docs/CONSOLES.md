# Registre des consoles MULTIVERSE

Ce document décrit les systèmes inscrits dans le registre technique. **Inscrit** signifie que MULTIVERSE sait associer un système à des extensions et à des cœurs candidats ; cela ne signifie pas que le parcours de jeu a été validé.

## Consoles et systèmes Libretro

| Console / système | Extensions reconnues | Cœurs candidats |
|---|---|---|
| NES | `.nes` | FCEUmm, Nestopia, Mesen |
| Sega SG-1000 | `.sg` | Genesis Plus GX |
| Pokémon Mini | `.min` | Pokémon Mini |
| Atari 5200 | `.a52` | Atari800 |
| Vectrex | `.vec` | Vecx |
| ColecoVision | `.col` | Gearcoleco, blueMSX |
| Intellivision | `.int` | FreeIntv |
| MSX | `.mx1`, `.mx2` | blueMSX, fMSX |
| ZX Spectrum | `.z80`, `.tap`, `.tzx` | Fuse |
| Commodore 64 | `.d64`, `.t64`, `.prg` | VICE |
| Famicom Disk System | `.fds` | Nestopia, FCEUmm |
| SNES | `.sfc`, `.smc` | Snes9x, Snes9x 2010 |
| Game Boy | `.gb` | Gambatte, mGBA |
| Game Boy Color | `.gbc` | Gambatte, mGBA |
| Game Boy Advance | `.gba` | mGBA, VBA-M |
| Nintendo DS | `.nds` | melonDS DS, DeSmuME |
| Nintendo Virtual Boy | `.vb`, `.vboy` | Beetle VB |
| PlayStation (PS1) | `.cue`, `.chd` | SwanStation, PCSX ReARMed, Beetle PSX HW |
| PlayStation Portable (PSP) | `.iso`, `.cso` | PPSSPP |
| Nintendo 64 | `.z64`, `.n64`, `.v64` | Mupen64Plus Next, ParaLLEl N64 |
| Sega Mega Drive / Genesis | `.md`, `.gen`, `.smd` | Genesis Plus GX, PicoDrive |
| Sega Master System | `.sms` | Genesis Plus GX |
| Sega Game Gear | `.gg` | Genesis Plus GX |
| Atari 2600 | `.a26` | Stella |
| Atari 7800 | `.a78` | ProSystem |
| Atari Lynx | `.lnx` | Handy |
| Atari Jaguar | `.j64`, `.jag` | Virtual Jaguar |
| NEC PC Engine / TurboGrafx-16 | `.pce` | Mednafen PCE Fast |
| Bandai WonderSwan | `.ws` | Mednafen WonderSwan |
| Bandai WonderSwan Color | `.wsc` | Mednafen WonderSwan |
| Neo Geo Pocket | `.ngp` | Mednafen NGP |
| Neo Geo Pocket Color | `.ngc` | Mednafen NGP |
| Sega Dreamcast | `.gdi`, `.cdi` | Flycast |

Les formats ambigus comme `.bin` ne sont pas scannés automatiquement. Les formats disque partagés entre plusieurs systèmes, notamment `.cue` et `.chd`, restent affectés au parcours existant PS1 jusqu'à la mise en place d'un import guidé permettant de choisir le système.

## Plateformes nécessitant un moteur externe

Ces plateformes sont maintenant répertoriées dans `core/app/external_consoles.py` et exposées par `GET /api/consoles` dans le champ `external_consoles`. Elles restent explicitement non prises en charge tant que leur moteur n'est pas intégré.

| Plateforme | Moteur candidat / piste | État |
|---|---|---|
| Sega CD / Mega-CD | PicoDrive / Genesis Plus GX | Intégration requise |
| Sega 32X | PicoDrive | Intégration requise |
| Nintendo Game & Watch | MAME (piste) | Recherche requise |
| PlayStation Vita | Vita3K | Moteur intégré · lancement local opt-in (`.vpk`, `.zip`) |
| PlayStation TV / Vita TV | Vita3K | Moteur intégré · lancement local opt-in (`.vpk`, `.zip`) |
| Neo Geo AES / MVS | FinalBurn Neo / Geolith | Intégration requise |
| Neo Geo CD | NeoCD / moteur compatible | Intégration requise |
| Sega NAOMI | Flycast | Intégration requise |
| Sammy Atomiswave | Flycast | Intégration requise |
| Amstrad GX4000 | Caprice32 / MAME | Recherche requise |
| Philips CD-i | MAME (piste) | Recherche requise |
| Sega Saturn | Mednafen / Beetle Saturn | Intégration requise |
| PlayStation 2 | PCSX2 | Intégration requise |
| GameCube | Dolphin | Intégration requise |
| Wii | Dolphin | Intégration requise |
| Nintendo 3DS | Azahar | Intégration requise |
| Wii U | Cemu | Intégration requise |
| Nintendo Switch | Moteur compatible à sélectionner | Intégration requise |
| Xbox originale | xemu | Moteur intégré · lancement local opt-in |
| Xbox 360 | Xenia | Moteur intégré · lancement local opt-in |
| PlayStation 4 | Piste expérimentale à évaluer | Recherche requise |
| Xbox One | Aucun moteur retenu | Recherche requise |
| PlayStation 5 | Aucun moteur retenu | Recherche requise |
| Xbox Series X|S | Aucun moteur retenu | Recherche requise |

Les noms ci-dessus sont des pistes d'intégration, pas des dépendances installées ni des garanties de compatibilité. Les plateformes récentes restent en recherche et ne sont pas annoncées comme jouables. MULTIVERSE ne fournit aucun jeu, firmware, BIOS ou clé propriétaire.

## Premiers moteurs externes intégrés

Dolphin (GameCube/Wii), PCSX2 (PS2), xemu (Xbox originale), Xenia (Xbox 360) et Vita3K (PS Vita / PlayStation TV) disposent maintenant d'une détection d'installation et d'une passerelle de lancement locale :

- `GET /api/external-engines` : état des moteurs Dolphin et PCSX2.
- `GET /api/external-engines/{engine_id}/status` : état du processus.
- `POST /api/external-engines/{engine_id}/launch` : lancement d'un fichier local.
- `POST /api/external-engines/{engine_id}/stop` : arrêt du processus.

Les identifiants de moteur sont `dolphin`, `pcsx2`, `xemu`, `xenia` et `vita3k`. Le lancement est désactivé par défaut et exige une requête loopback ainsi que `MV_ENABLE_EXTERNAL_LAUNCH=1`. Les exécutables peuvent être indiqués via `MV_DOLPHIN`, `MV_PCSX2`, `MV_XEMU`, `MV_XENIA` et `MV_VITA3K`, ou détectés dans le PATH.

Formats acceptés par cette passerelle : Dolphin (`.iso`, `.gcm`, `.wbfs`, `.rvz`, `.wia`, `.gcz`) ; PCSX2 (`.iso`) ; xemu (`.iso`, image XISO requise) ; Xenia (`.iso`, `.xex`) ; Vita3K (`.vpk`, `.zip`, transmis comme chemin de contenu à l’interface de l’émulateur). Pour Vita3K, les applications commerciales doivent être installées et compatibles avec l’émulateur ; le lancement du paquet n’est pas une garantie de compatibilité. Pour xemu, l'extension `.iso` ne garantit pas que l'image est au format XISO attendu. Xenia peut aussi nécessiter des conteneurs ou dossiers de jeux qui ne sont pas encore gérés par cette passerelle. Le démarrage d'un émulateur ne garantit pas que le jeu fonctionne : BIOS, firmware, configuration, contrôles et compatibilité restent à valider sur chaque jeu. Aucun jeu, BIOS ou firmware n'est fourni.

## PlayStation 3

La PS3 n'utilise pas Libretro dans MULTIVERSE. Elle possède une intégration séparée avec RPCS3 : détection de l'exécutable, validation de la cible de démarrage et gestion contrôlée du processus. La page d'accueil affiche l'état de RPCS3 et propose les commandes locales de lancement/arrêt. Le lancement reste désactivé par défaut et exige `MV_ENABLE_PS3_LAUNCH=1`. Le jeu s'ouvre dans RPCS3 sur le PC ; le flux vidéo/audio RPCS3 vers le navigateur et la validation de jeux réels restent des travaux distincts.

## États affichés

- **Moteur détecté** : un fichier de cœur correspondant a été trouvé dans les dossiers configurés.
- **Moteur à installer** : aucun des cœurs candidats n'a été trouvé.
- **Vérifié en jeu** : statut réservé à un parcours réel documenté (démarrage, image, son, commandes, sauvegarde et stabilité).

L'API `GET /api/consoles` retourne les 33 entrées Libretro, les plateformes externes planifiées et l'état de détection RPCS3. La page d'accueil affiche cet état au chargement.

Au lancement d'un jeu Libretro, MULTIVERSE compare aussi l'extension du fichier à la liste `valid_extensions` annoncée par le cœur. Si le format n'est pas annoncé, le chargement est refusé avec un message indiquant les formats déclarés. Si le cœur ne publie pas cette métadonnée, le moteur tente le chargement et reste seul juge de l'acceptation du jeu.

## Emplacements des cœurs

MULTIVERSE cherche d'abord dans le dossier `cores/` du projet, puis dans quelques emplacements Linux courants :

- `/usr/lib/x86_64-linux-gnu/libretro`
- `/usr/lib/libretro`
- `/usr/lib64/libretro`

Le projet ne télécharge pas automatiquement les cœurs. L'utilisateur doit obtenir et installer des versions compatibles, en respectant leurs licences et les conditions de distribution.

## Limites connues

- La détection d'un fichier de cœur ne garantit pas que le cœur se charge ni qu'il accepte chaque jeu.
- Certains cœurs peuvent nécessiter des fichiers système/BIOS fournis légalement par l'utilisateur ; MULTIVERSE ne les distribue pas.
- Certains formats nécessitent des fichiers associés dans le même dossier.
- Les systèmes 3D et portables plus récents peuvent demander davantage de ressources.
- PS2, GameCube, Wii, Wii U, Switch, Xbox et les générations PlayStation récentes nécessitent des intégrations de moteurs distinctes : ils ne sont pas déclarés comme jouables par ce registre Libretro.
- Les systèmes inscrits mais non testés doivent rester marqués « à valider » dans la documentation de sortie.
