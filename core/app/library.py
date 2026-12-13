"""Liste des jeux du dossier à partir du registre central des consoles."""
from pathlib import Path

from .consoles import EXTENSIONS


def console_of(path):
    """Console d'un fichier de jeu d'après son extension, ou None."""
    return EXTENSIONS.get(Path(path).suffix.lower())


def state_filename(game_id):
    """Nom de fichier sûr pour la sauvegarde d'état d'un jeu."""
    return game_id.replace("/", "__").replace("\\", "__") + ".state"


def list_games(games_dir):
    """Retourne les jeux détectés dans games/, y compris les sous-dossiers."""
    root = Path(games_dir)
    if not root.is_dir():
        return []
    games = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        console = console_of(path)
        if console is None:
            continue
        games.append({
            "id": path.relative_to(root).as_posix(),
            "name": path.stem,
            "console": console,
        })
    games.sort(key=lambda game: (game["name"].lower(), game["id"]))
    return games


def resolve_game(games_dir, game_id):
    """Retourne le chemin d'un jeu valide dans la bibliothèque, sinon None."""
    root = Path(games_dir).resolve()
    candidate = (root / game_id).resolve()
    if root not in candidate.parents:
        return None
    if not candidate.is_file() or candidate.suffix.lower() not in EXTENSIONS:
        return None
    return candidate
