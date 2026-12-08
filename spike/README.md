# Test de faisabilité

Ce test ouvre la V1. Il se fait avant d'écrire le moteur, la liste des jeux ou le reste.

## Ce qu'il doit prouver

Un jeu NES tourne côté serveur et s'affiche dans un navigateur, avec le son et les touches du clavier.

## Comment juger

Réussi si, sur ta machine de test :

- l'image est fluide, sans saccades visibles ;
- le son n'a pas de coupures ni de décalage gênant avec l'image ;
- les touches répondent sans retard gênant.

Note pour chaque essai : la méthode essayée, ce qui a marché, ce qui a échoué, le ressenti sur la fluidité.

## Si le test échoue

On change de méthode de diffusion avant d'écrire le reste. On ne continue pas en espérant que ça s'arrange.

## Méthodes à essayer, dans cet ordre

1. Images envoyées au navigateur par WebSocket, son joué par le navigateur, touches renvoyées par le même WebSocket.
2. Si la méthode 1 ne tient pas : une autre méthode de diffusion, à choisir selon ce que le test aura montré.

## Lancer le test de diffusion

```bash
pip install pillow numpy
python3 spike/stream_spike.py
```

Ouvre `http://127.0.0.1:8765`, clique sur Démarrer et appuie sur une touche : le carré devient orange et le son monte d'une octave. La page affiche les images par seconde, le débit, la latence touche vers image et les coupures de son. Sans option, le moteur est factice : ce mode ne prouve pas libretro.

## Tester avec un vrai cœur libretro (Linux)

Il te faut un cœur libretro NES (un fichier `.so`) et un jeu NES que tu possèdes légalement, ou un jeu libre de droits.

- **Cœur :** les cœurs de RetroArch s'appellent par exemple `fceumm_libretro.so` ou `nestopia_libretro.so`. Cherche-les avec `apt search libretro` ou dans le dossier des cœurs de RetroArch ; sur le site de libretro, ils se téléchargent aussi (à vérifier, je n'ai pas pu tester ces sources depuis mon bac à sable).
- **Lancer :**

```bash
pip install pillow numpy
python3 spike/stream_spike.py --core /chemin/fceumm_libretro.so --rom /chemin/jeu.nes
```

Le serveur affiche au démarrage le cœur chargé, la taille d'image, les images par seconde et la fréquence du son. Ouvre ensuite `http://127.0.0.1:8765`, clique sur Démarrer et joue : flèches, X = A, Z = B, S = X, A = Y, Entrée = Start, Maj = Select, Q = L, W = R.

Si le cœur refuse le jeu ou plante, copie-moi le message affiché dans le terminal.

**Pas de son ?** Ouvre `spike/audio_test.html` directement dans ton navigateur et clique sur les deux boutons : ils testent le son sans MULTIVERSE. Si aucun des deux ne sonne, le problème vient du navigateur ou du système audio, pas de MULTIVERSE.

## Résultats

### 7 déc. 2026, bac à sable, moteur factice, Chromium sans écran, en local

Méthode 1 (JPEG par WebSocket, son PCM, touches en retour), 256x240 à 60 images/s :

| Mesure | Résultat |
| --- | --- |
| Images par seconde (serveur et navigateur) | 60 |
| Encodage JPEG par image | environ 0,5 ms |
| Débit | environ 473 ko/s |
| Latence touche vers image affichée | moyenne 7 ms, p95 10 ms, max 10 ms (27 essais) |
| Coupures de son | 0 |

**Ce que ça prouve :** le chemin « images JPEG + son PCM par WebSocket, touches en retour » tient 60 images/s dans un vrai navigateur, avec un coût d'encodage très faible.

**Ce que ça ne prouve pas :**
- libretro n'est pas testé : aucun cœur ni jeu n'était disponible dans ce bac à sable.
- La latence est mesurée en local, sans réseau. Sur ta machine et ton réseau, elle sera plus haute.
- Le damier compresse bien : de vraies images de jeu donneront un débit plus élevé.
- Le son n'a pas été écouté : le navigateur sans écran n'a pas de sortie audio. Seuls l'état du lecteur et l'absence de coupures ont été mesurés.

### 7 déc. 2026, ta machine (photo de l'écran)

- 60 images/s et 472 ko/s : l'image tient la cadence, comme dans le bac à sable.
- Son bloqué (« suspended ») et 0 essai de touche : le navigateur bloque le son tant qu'on n'a pas cliqué ou appuyé sur une touche, et aucune touche n'avait été enregistrée. Correction : la page réessaie d'activer le son à chaque clic ou touche, et n'accumule plus de son tant qu'il est bloqué.
- Après correction, dans Chromium avec un vrai clic et de vraies touches : son « running », 0 coupure, latence touche vers image 11 ms en moyenne (8 essais, en local).

### 8 déc. 2026, ta machine, vrai cœur NES et vrai jeu (photo de l'écran)

| Mesure | Résultat |
| --- | --- |
| Image | le jeu s'affiche, 256x240, 60 images/s |
| Débit | 2182 ko/s (environ 17 Mbit/s) |
| Latence touche vers image affichée | moyenne 13,3 ms, p95 20 ms, max 21 ms (82 essais, en local) |
| Son | « suspended » : bloqué par le navigateur, rien d'écouté |

**Ce que ça prouve :** le moteur libretro fait tourner un vrai jeu NES et la diffusion tient 60 images/s avec des touches réactives.

**Ce que ça montre :**
- Le débit d'un vrai jeu est 4,6 fois celui du damier. En local ça passe ; sur Internet (RunPod) 17 Mbit/s par joueur serait lourd. À traiter avant la V3 : qualité JPEG plus basse (`--jpeg-quality`, essaie 50), puis un vrai codec vidéo.
- Le son reste bloqué sur ton navigateur malgré le clic et les touches. Cause inconnue pour l'instant. La page affiche maintenant la fréquence du lecteur, l'erreur éventuelle du navigateur et un bouton « Activer le son ».

### À faire sur ta machine

- [x] Lancer `stream_spike.py`, écouter le son, juger la fluidité et la réactivité à la main (validé par Dylan le 8 déc. 2026 avec le moteur factice : image fluide, son présent, touches réactives)
- [x] Moteur libretro écrit (`core/app/engines/libretro.py`) et branché sur le test : testé avec un faux cœur C (image, touches, son, états)
- [x] Le faire tourner avec un vrai cœur NES : image et touches validées le 8 déc. 2026
- [ ] Faire marcher le son avec le vrai cœur : mis de côté le 8 déc. 2026 à la demande de Dylan ; à reprendre avec `spike/audio_test.html` ; le critère de fin de la V1 l'inclut toujours
- [ ] Mesurer le débit avec `--jpeg-quality 50` et juger la netteté
