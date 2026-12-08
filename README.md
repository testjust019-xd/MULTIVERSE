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
  app/main.py                 API et service de la page web
  app/library.py              liste des jeux d'un dossier
  app/engines/base.py         interface Moteur
  app/engines/libretro.py     moteur de la V1 (testé avec un faux cœur)
web/        interface (index.html, app.js)
spike/      test de faisabilité
games/      tes jeux (ignorés par Git)
bios/       tes BIOS (ignorés par Git)
saves/      tes sauvegardes d'état (ignorées par Git)
```

## Lancer le serveur

```bash
pip install -r requirements.txt
cd core
uvicorn app.main:app --reload
```

Puis ouvre `http://127.0.0.1:8000`. Le dossier de jeux est `games/` par défaut ; change-le avec la variable `MV_GAMES`.

## Tests

```bash
cd core
python -m unittest discover -s tests   # le test libretro compile un faux cœur : il faut gcc, sinon il est ignoré
```

## État

- [~] Test de faisabilité : diffusion validée avec un moteur factice, reste un vrai jeu NES (voir `spike/README.md`)
- [~] Moteur libretro : écrit et testé avec un faux cœur, reste un vrai cœur NES
- [ ] Liste des jeux et bouton Jouer
- [ ] Clavier, puis manette
- [ ] Sauvegarde et chargement d'état
- [ ] Critère de fin testé, tag `v0.1.0`

La licence reste à choisir, après vérification de celles des cœurs libretro retenus.
