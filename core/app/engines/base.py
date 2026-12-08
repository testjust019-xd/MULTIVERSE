"""Interface Moteur : le contrat que chaque moteur respecte.

Le coeur ne connaît aucun moteur précis, il ne parle qu'à cette interface.
Ajouter un moteur plus tard (QEMU, etc.) ne doit pas modifier le coeur.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

# Noms des touches que le coeur envoie à un moteur (manette type SNES).
BUTTONS = ("up", "down", "left", "right", "a", "b", "x", "y", "l", "r", "start", "select")


@dataclass
class Frame:
    """Une image et le son qui va avec, produits par un moteur."""

    width: int
    height: int
    rgb: bytes  # image brute, 3 octets par pixel
    audio: bytes  # son brut PCM 16 bits, canaux entrelacés
    sample_rate: int
    channels: int = 2


class Engine(ABC):
    name: str = ""
    consoles: frozenset = frozenset()
    fps: float = 60.0  # images par seconde du jeu chargé

    @abstractmethod
    def load(self, game_path: Path) -> None:
        """Charge un jeu."""

    @abstractmethod
    def run_frame(self) -> Frame:
        """Fait avancer le jeu d'une image et la retourne."""

    @abstractmethod
    def set_input(self, state: dict) -> None:
        """Reçoit l'état des touches : {nom de touche: appuyée ou non}, noms dans BUTTONS."""

    @abstractmethod
    def save_state(self) -> bytes:
        """Retourne l'état courant du jeu."""

    @abstractmethod
    def load_state(self, data: bytes) -> None:
        """Restaure un état sauvegardé."""

    @abstractmethod
    def close(self) -> None:
        """Libère le moteur."""
