"""Détection et préparation de lancement RPCS3.

Ce module ne télécharge aucun composant et ne démarre aucun jeu automatiquement.
Les jeux et le firmware restent fournis et configurés par l'utilisateur.
"""
import os
import shutil
from pathlib import Path


def find_rpcs3(explicit_path=None):
    """Trouve l'exécutable RPCS3 configuré ou présent dans le PATH."""
    candidates = []
    if explicit_path:
        candidates.append(Path(explicit_path).expanduser())
    configured = os.environ.get("MV_RPCS3")
    if configured:
        candidates.append(Path(configured).expanduser())
    for name in ("rpcs3", "rpcs3.AppImage", "RPCS3.exe"):
        found = shutil.which(name)
        if found:
            candidates.append(Path(found))
    for candidate in candidates:
        try:
            resolved = candidate.resolve(strict=True)
        except OSError:
            continue
        if resolved.is_file() and os.access(resolved, os.X_OK):
            return resolved
    return None


def inspect_rpcs3(explicit_path=None):
    """État RPCS3 adapté à l'API système."""
    executable = find_rpcs3(explicit_path)
    return {
        "installed": executable is not None,
        "executable": str(executable) if executable else None,
        "integration": "detected_only",
        "message": (
            "RPCS3 détecté. Le lancement et la compatibilité doivent encore être validés."
            if executable else
            "RPCS3 introuvable. Configure MV_RPCS3 ou installe-le séparément."
        ),
    }


def resolve_ps3_boot_target(game_path):
    """Valide un dossier de jeu PS3 ou un EBOOT.BIN sans accepter de chemin inexistant."""
    path = Path(game_path).expanduser().resolve(strict=True)
    if path.is_file() and path.name.lower() == "eboot.bin":
        return path
    if not path.is_dir():
        raise ValueError("Le jeu PS3 doit être un dossier de jeu ou un EBOOT.BIN.")
    candidates = (
        path / "PS3_GAME" / "USRDIR" / "EBOOT.BIN",
        path / "USRDIR" / "EBOOT.BIN",
        path / "EBOOT.BIN",
    )
    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()
    raise ValueError("Aucun EBOOT.BIN trouvé dans ce dossier de jeu PS3.")


def build_launch_command(executable, game_path):
    """Construit une commande argv sûre ; ne lance aucun processus."""
    exe = Path(executable).expanduser().resolve(strict=True)
    if not exe.is_file() or not os.access(exe, os.X_OK):
        raise ValueError("Exécutable RPCS3 invalide ou non exécutable.")
    target = resolve_ps3_boot_target(game_path)
    return [str(exe), str(target)]
