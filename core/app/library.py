"""Liste des jeux d'un dossier. Sans dépendance : testable seule."""
from pathlib import Path

# Extension -> console. Liste de départ de la V1, à confirmer par les tests.
EXTENSIONS = {
    ".nes": "NES",
    ".sfc": "SNES",
    ".smc": "SNES",
    ".gb": "Game Boy",
    ".gbc": "Game Boy Color",
    ".gba": "GBA",
}


def console_of(path):
    """Console d'un fichier de jeu d'après son extension, ou None."""
    return EXTENSIONS.get(Path(path).suffix.lower())


def state_filename(game_id):
    """Nom de fichier sûr pour la sauvegarde d'état d'un jeu : dossiers remplacés, extension .state."""
    return game_id.replace("/", "__").replace("\\", "__") + ".state"


def list_games(games_dir):
    """Retourne les jeux trouvés dans games_dir (sous-dossiers compris), triés par nom.

    Chaque jeu est un dict : id (chemin relatif, avec des /), name, console.
    Un dossier absent donne une liste vide.
    """
    root = Path(games_dir)
    if not root.is_dir():
        return []
    games = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        console = EXTENSIONS.get(path.suffix.lower())
        if console is None:
            continue
        games.append(
            {
                "id": path.relative_to(root).as_posix(),
                "name": path.stem,
                "console": console,
            }
        )
    games.sort(key=lambda g: (g["name"].lower(), g["id"]))
    return games


def resolve_game(games_dir, game_id):
    """Retourne le chemin d'un jeu à partir de son id, ou None s'il est inconnu ou hors du dossier."""
    root = Path(games_dir).resolve()
    candidate = (root / game_id).resolve()
    if root not in candidate.parents:
        return None
    if not candidate.is_file() or candidate.suffix.lower() not in EXTENSIONS:
        return None
    return candidate
