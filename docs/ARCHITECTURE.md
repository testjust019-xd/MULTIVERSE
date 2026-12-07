# Architecture de la V1

Le serveur fait tourner le jeu ; le navigateur affiche l'image, joue le son et envoie les touches.

```
Navigateur                    Serveur MULTIVERSE
Interface web  -- commandes -->  Coeur (API, sessions, états) -- lance --> Moteurs
Lecteur        <-- image+son --  Capture et encodage          <---------- (libretro en V1,
Clavier/manette -- entrées --->  Relais des entrées ---------------------->  QEMU et autres plus tard)
```

## Composants

| Composant | Rôle | Fichier |
| --- | --- | --- |
| Coeur | API, liste des jeux, sessions, états | `core/app/main.py`, `core/app/library.py` |
| Interface Moteur | Contrat que chaque moteur respecte | `core/app/engines/base.py` |
| Moteur libretro | Seul moteur de la V1 | `core/app/engines/libretro.py` |
| Capture et encodage | Transforme image et son en flux pour le navigateur | à écrire après le test de faisabilité |
| Interface web | Liste des jeux, lecteur, entrées | `web/` |

## Décisions

- Le coeur ne connaît aucun moteur précis : il parle à l'interface Moteur. Ajouter QEMU en V4 ne doit pas modifier le coeur.
- Pile proposée pour le coeur : Python avec FastAPI et WebSocket. À confirmer par le test de faisabilité.
- La méthode de diffusion image et son n'est pas choisie : le test de faisabilité la décide.
- BIOS et jeux sont fournis par l'utilisateur dans `bios/` et `games/`, jamais embarqués.
