"""Recherche du cœur libretro associé à chaque console."""
from pathlib import Path

from .consoles import CONSOLES

CANDIDATES = {
    console["short_name"]: console["cores"]
    for console in CONSOLES
}

SYSTEM_DIRS = [
    "/usr/lib/x86_64-linux-gnu/libretro",
    "/usr/lib/libretro",
    "/usr/lib64/libretro",
]


def find_core(console, cores_dirs):
    """Retourne le premier cœur installé parmi les candidats de cette console."""
    for name in CANDIDATES.get(console, []):
        for directory in cores_dirs:
            path = Path(directory) / name
            if path.is_file():
                return path
    return None
