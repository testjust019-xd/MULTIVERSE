"""Gestion contrôlée du processus RPCS3.

Le lancement est explicite, opt-in et sans shell. Ce module ne distribue
aucun jeu ni firmware et ne prétend pas mesurer la compatibilité.
"""
import subprocess
import threading
from pathlib import Path

from .rpcs3 import build_launch_command, find_rpcs3


class Rpcs3Manager:
    """Gère au plus un processus RPCS3 pour cette instance MULTIVERSE."""

    def __init__(self):
        self._process = None
        self._game = None
        self._lock = threading.Lock()

    def status(self):
        with self._lock:
            process = self._process
            if process is None:
                return {"running": False, "pid": None, "game": None, "return_code": None}
            return_code = process.poll()
            if return_code is not None:
                self._process = None
                game = self._game
                self._game = None
                return {"running": False, "pid": None, "game": game, "return_code": return_code}
            return {
                "running": True,
                "pid": process.pid,
                "game": self._game,
                "return_code": None,
            }

    def start(self, game_path, executable=None):
        with self._lock:
            if self._process is not None and self._process.poll() is None:
                raise RuntimeError("RPCS3 est déjà en cours d'exécution.")
            self._process = None
            self._game = None

            resolved_executable = find_rpcs3(executable)
            if resolved_executable is None:
                raise FileNotFoundError("RPCS3 est introuvable ou non exécutable.")
            command = build_launch_command(resolved_executable, game_path)
            process = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                shell=False,
                close_fds=True,
            )
            self._process = process
            self._game = str(Path(game_path).expanduser().resolve())
            return {"running": True, "pid": process.pid, "game": self._game, "return_code": None}

    def stop(self):
        with self._lock:
            process = self._process
            game = self._game
            if process is None or process.poll() is not None:
                self._process = None
                self._game = None
                return {"running": False, "pid": None, "game": game, "return_code": process.returncode if process else None}
            process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=2)
        with self._lock:
            self._process = None
            self._game = None
        return {"running": False, "pid": None, "game": game, "return_code": process.returncode}


manager = Rpcs3Manager()
