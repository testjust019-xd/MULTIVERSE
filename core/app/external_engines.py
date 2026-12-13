"""Détection et lancement local opt-in des moteurs externes.

La passerelle couvre Dolphin, PCSX2, xemu, Xenia et Vita3K.
Elle ne télécharge ni jeux, ni BIOS, ni firmware.
"""
import os
import shutil
import subprocess
import threading
from pathlib import Path

ENGINES = {
    "dolphin": {
        "name": "Dolphin",
        "env": "MV_DOLPHIN",
        "commands": ("dolphin-emu", "dolphin"),
        "platforms": ("gamecube", "wii"),
        "extensions": {".iso", ".gcm", ".wbfs", ".rvz", ".wia", ".gcz"},
        "arguments": lambda path: [str(path)],
    },
    "pcsx2": {
        "name": "PCSX2",
        "env": "MV_PCSX2",
        "commands": ("pcsx2-qt", "pcsx2"),
        "platforms": ("ps2",),
        "extensions": {".iso"},
        "arguments": lambda path: [str(path)],
    },
    "xemu": {
        "name": "xemu",
        "env": "MV_XEMU",
        "commands": ("xemu",),
        "platforms": ("xbox",),
        "extensions": {".iso"},
        "arguments": lambda path: ["-dvd_path", str(path)],
    },
    "xenia": {
        "name": "Xenia",
        "env": "MV_XENIA",
        "commands": ("xenia", "xenia-canary"),
        "platforms": ("xbox360",),
        "extensions": {".iso", ".xex"},
        "arguments": lambda path: [str(path)],
    },
    "vita3k": {
        "name": "Vita3K",
        "env": "MV_VITA3K",
        "commands": ("vita3k", "Vita3K"),
        "platforms": ("psvita", "playstationtv"),
        "extensions": {".vpk", ".zip"},
        "arguments": lambda path: [str(path)],
    },
}


def find_engine(engine_id):
    """Trouve un exécutable configuré ou présent dans PATH."""
    config = ENGINES.get(engine_id)
    if config is None:
        raise ValueError("Moteur externe inconnu.")
    candidates = []
    configured = os.environ.get(config["env"])
    if configured:
        candidates.append(Path(configured).expanduser())
    for command in config["commands"]:
        found = shutil.which(command)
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


def list_engine_status():
    """État de détection des deux premiers moteurs externes."""
    result = []
    for engine_id, config in ENGINES.items():
        executable = find_engine(engine_id)
        result.append({
            "id": engine_id,
            "name": config["name"],
            "platforms": list(config["platforms"]),
            "installed": executable is not None,
            "executable": str(executable) if executable else None,
            "launch_enabled": os.environ.get("MV_ENABLE_EXTERNAL_LAUNCH") == "1",
        })
    return result


class ExternalEngineManager:
    """Gère un processus par moteur ; lancement local et activation explicite."""

    def __init__(self):
        self._processes = {}
        self._games = {}
        self._lock = threading.Lock()

    def status(self, engine_id):
        if engine_id not in ENGINES:
            raise ValueError("Moteur externe inconnu.")
        with self._lock:
            process = self._processes.get(engine_id)
            if process is None:
                return {"running": False, "pid": None, "game": None, "return_code": None}
            code = process.poll()
            if code is not None:
                self._processes.pop(engine_id, None)
                game = self._games.pop(engine_id, None)
                return {"running": False, "pid": None, "game": game, "return_code": code}
            return {"running": True, "pid": process.pid, "game": self._games.get(engine_id), "return_code": None}

    def start(self, engine_id, game_path):
        config = ENGINES.get(engine_id)
        if config is None:
            raise ValueError("Moteur externe inconnu.")
        path = Path(game_path).expanduser().resolve(strict=True)
        if not path.is_file():
            raise ValueError("Le jeu doit être un fichier local existant.")
        if path.suffix.lower() not in config["extensions"]:
            allowed = ", ".join(sorted(config["extensions"]))
            raise ValueError(f"Format non reconnu pour {config['name']}. Formats acceptés : {allowed}.")
        executable = find_engine(engine_id)
        if executable is None:
            raise FileNotFoundError(f"{config['name']} est introuvable. Configure {config['env']} ou installe-le séparément.")
        command = [str(executable), *config["arguments"](path)]
        with self._lock:
            current = self._processes.get(engine_id)
            if current is not None and current.poll() is None:
                raise RuntimeError(f"{config['name']} est déjà en cours d'exécution.")
            process = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                shell=False,
                close_fds=True,
            )
            self._processes[engine_id] = process
            self._games[engine_id] = str(path)
            return {"running": True, "pid": process.pid, "game": str(path), "return_code": None}

    def stop(self, engine_id):
        if engine_id not in ENGINES:
            raise ValueError("Moteur externe inconnu.")
        with self._lock:
            process = self._processes.get(engine_id)
            game = self._games.get(engine_id)
            if process is None or process.poll() is not None:
                self._processes.pop(engine_id, None)
                self._games.pop(engine_id, None)
                return {"running": False, "pid": None, "game": game, "return_code": process.returncode if process else None}
            process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=2)
        with self._lock:
            self._processes.pop(engine_id, None)
            self._games.pop(engine_id, None)
        return {"running": False, "pid": None, "game": game, "return_code": process.returncode}


manager = ExternalEngineManager()
