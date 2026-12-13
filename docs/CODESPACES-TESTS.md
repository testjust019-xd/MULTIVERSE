# Validation dans GitHub Codespaces

Ce guide exécute les tests automatisés du dépôt sans nécessiter de jeux commerciaux, de BIOS ou de firmware.

## 1. Ouvrir l'environnement

Dans GitHub, ouvre le dépôt MULTIVERSE, sélectionne la branche `codex/dec-18-release`, puis lance un Codespace.

## 2. Installer les dépendances

À la racine du dépôt :

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Le test du moteur Libretro compile un faux cœur C. Codespaces Ubuntu fournit normalement un compilateur ; si nécessaire :

```bash
sudo apt-get update
sudo apt-get install -y build-essential
```

## 3. Lancer toute la suite

```bash
cd core
python -m unittest discover -s tests -v
```

Résultat attendu : tous les tests passent. Si un test échoue, conserver le traceback complet avant de modifier le code.

## 4. Vérifier l'API

Depuis `core/`, démarrer le serveur :

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Dans l'onglet Ports de Codespaces, ouvrir le port 8000 en privé, puis vérifier :

- `/api/health` : état du serveur.
- `/api/system` : rapport matériel et détection RPCS3.
- `/api/games` : bibliothèque locale.
- `/api/ps3/status` : état du gestionnaire RPCS3 (sans démarrer de jeu).

Le rapport matériel est descriptif. Il ne certifie pas que les jeux PS3 fonctionneront à pleine vitesse.

## 5. Limites de cette validation

- Les tests automatisés valident la détection matérielle, la construction sûre de la commande RPCS3, le gestionnaire de processus (avec processus simulé), la bibliothèque et le moteur Libretro factice.
- Codespaces ne remplace pas un test de jeu réel sur un PC équipé d'un CPU et d'un GPU adaptés.
- L'adaptateur RPCS3 actuel détecte l'émulateur et prépare une commande ; le démarrage réel, le contrôle de processus, la capture vidéo/audio et la compatibilité des titres ne sont pas encore implémentés.
- Aucun jeu, BIOS, firmware ou clé propriétaire n'est fourni par MULTIVERSE.
