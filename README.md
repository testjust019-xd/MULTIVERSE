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
docs/       ARCHITECTURE, V1, V2-LIST
core/       serveur Python (FastAPI)
  app/main.py                 API et WebSocket de jeu (pas encore lancé, voir État)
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

- [~] Test de faisabilité : image et touches validées avec un vrai jeu NES, reste le son (voir `spike/README.md`)
- [x] Moteur libretro : validé avec un vrai cœur NES (image et touches)
- [~] Liste des jeux et bouton Jouer : écrits et testés dans Chromium avec un serveur de remplacement ; `main.py` n'a pas encore été lancé (FastAPI non installable là où il a été écrit)
- [~] Clavier validé chez toi (test de diffusion) ; manette codée et testée avec une fausse manette, pas avec une vraie
- [~] Sauvegarde et chargement d'état : testés avec le faux cœur, pas encore avec un vrai
- [ ] Critère de fin testé, tag `v0.1.0`

La licence reste à choisir, après vérification de celles des cœurs libretro retenus.
