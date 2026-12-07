"""Moteur libretro : le seul moteur de la V1.

Volontairement vide. On l'écrit après le test de faisabilité (spike/README.md),
une fois la méthode de diffusion image et son choisie.
"""
from pathlib import Path

from .base import Engine, Frame


class LibretroEngine(Engine):
    name = "libretro"
    consoles = frozenset({"NES", "SNES", "Game Boy", "Game Boy Color", "GBA"})

    def load(self, game_path: Path) -> None:
        raise NotImplementedError("Moteur libretro pas encore écrit (voir spike/README.md)")

    def run_frame(self) -> Frame:
        raise NotImplementedError

    def set_input(self, state: dict) -> None:
        raise NotImplementedError

    def save_state(self) -> bytes:
        raise NotImplementedError

    def load_state(self, data: bytes) -> None:
        raise NotImplementedError

    def close(self) -> None:
        raise NotImplementedError
