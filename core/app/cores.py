"""Recherche du cœur libretro à utiliser pour chaque console. Sans dépendance : testable seule."""
from pathlib import Path

# Console -> noms de cœurs, du préféré au dernier recours. Liste de départ, à confirmer par les tests.
CANDIDATES = {
    "NES": ["fceumm_libretro.so", "nestopia_libretro.so", "mesen_libretro.so"],
    "SNES": ["snes9x_libretro.so", "snes9x2010_libretro.so"],
    "Game Boy": ["gambatte_libretro.so", "mgba_libretro.so"],
    "Game Boy Color": ["gambatte_libretro.so", "mgba_libretro.so"],
    "GBA": ["mgba_libretro.so", "vbam_libretro.so"],
}

# Où cherche-t-on en plus du dossier cores/ du projet (emplacements courants sous Linux).
SYSTEM_DIRS = [
    "/usr/lib/x86_64-linux-gnu/libretro",
    "/usr/lib/libretro",
    "/usr/lib64/libretro",
]


def find_core(console, cores_dirs):
    """Retourne le chemin du premier cœur trouvé pour cette console, ou None."""
    for name in CANDIDATES.get(console, []):
        for directory in cores_dirs:
            path = Path(directory) / name
            if path.is_file():
                return path
    return None
