# MULTIVERSE

Plateforme open source qui lance des consoles et des systèmes depuis un navigateur : image, son, clavier et manette.

**Version actuelle : V1 en construction.** La V1 fait une seule chose : jouer à des consoles légères (NES, SNES, Game Boy, GBA) en local, via une page web, avec un seul utilisateur.

## Règles du projet

1. La V1 est verrouillée : son périmètre est dans `docs/V1.md` et ne change plus.
2. Une idée nouvelle va dans `docs/V2-LIST.md`, pas dans le code de la V1.
3. Terminé = le critère de fin de `docs/V1.md` testé à la main, puis un tag Git.
4. Aucun BIOS, firmware ni jeu n'est embarqué : tu fournis les tiens, obtenus légalement.

## Structure

```
docs/       ARCHITECTURE, V1, V2-LIST, plan de sortie
core/       serveur Python (FastAPI)
  app/main.py                 API FastAPI et WebSocket de jeu
  app/session.py              session de jeu : boucle du moteur, protocole, sauvegarde d'état
  app/library.py              liste des jeux d'un dossier
  app/cores.py                quel cœur libretro pour quelle console
  app/engines/base.py         interface Moteur
  app/engines/libretro.py     moteur de la V1 (validé avec un vrai cœur NES)
web/        interface (liste, lecteur, clavier, manette, sauvegarde d'état)
spike/      test de faisabilité
games/      tes jeux (ignorés par Git)
cores/      tes cœurs libretro, fichiers *_libretro.so (ignorés par Git)
bios/       tes BIOS (ignorés par Git)
saves/      tes sauvegardes d'état (ignorées par Git)
```

## Lancer le serveur

```bash
pip install -r requirements.txt
cd core
uvicorn app.main:app --reload
```

Puis ouvre `http://127.0.0.1:8000`.

- **État système :** `GET /api/system` retourne les informations matérielles détectables et indique si RPCS3 est installé. Cette détection ne garantit pas la compatibilité PS3.
- **Codespaces :** suis [`docs/CODESPACES-TESTS.md`](docs/CODESPACES-TESTS.md) pour exécuter les tests et vérifier l'API.

- **Jeux :** mets-les dans `games/` (extensions `.nes`, `.sfc`, `.smc`, `.gb`, `.gbc`, `.gba`).
- **Cœurs :** mets les fichiers `*_libretro.so` dans `cores/`. Le serveur cherche aussi dans `/usr/lib/x86_64-linux-gnu/libretro` et deux autres emplacements courants. Noms reconnus : `fceumm` ou `nestopia` (NES), `snes9x` (SNES), `gambatte` ou `mgba` (Game Boy), `mgba` (GBA).
- **Autres dossiers :** variables `MV_GAMES`, `MV_CORES`, `MV_BIOS`, `MV_SAVES`. Qualité JPEG : `MV_JPEG_QUALITY` (80 par défaut ; plus bas = moins de débit).
- Un jeu dont la console n'a pas de cœur apparaît avec le bouton Jouer grisé.

## Tests

```bash
cd core
python -m unittest discover -s tests   # le test libretro compile un faux cœur : il faut gcc, sinon il est ignoré
```

## État

Le suivi accéléré de la sortie du 18 décembre est dans [`docs/RELEASE-PLAN-2026-12-18.md`](docs/RELEASE-PLAN-2026-12-18.md). La PS3 n'est pas encore intégrée : aucun adaptateur RPCS3 ni test de compatibilité PS3 n'est présent dans cette version du dépôt. Ne pas annoncer la PS3 comme stable avant des essais réels sur du matériel compatible et une liste de jeux vérifiés.


- [~] Test de faisabilité : image et touches validées avec un vrai jeu NES, reste le son (voir `spike/README.md`)
- [x] Moteur libretro : validé avec un vrai cœur NES (image et touches)
- [x] Liste des jeux et bouton Jouer : serveur lancé et validé chez toi
- [x] Clavier validé chez toi ; manette codée et testée avec une fausse manette, pas encore avec une vraie
- [x] Sauvegarde et chargement d'état : validés chez toi avec un vrai cœur
- [ ] Critère de fin testé, tag `v0.1.0`

La licence reste à choisir, après vérification de celles des cœurs libretro retenus.
