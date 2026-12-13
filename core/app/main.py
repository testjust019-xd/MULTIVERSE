"""Coeur de MULTIVERSE (V1) : API, session de jeu et service de la page web.

Ce fichier ne fait que brancher le serveur web sur la logique de session.py.
Il n'a pas encore été lancé : FastAPI n'était pas installable là où il a été écrit.
"""
import json
import os
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles

from .cores import SYSTEM_DIRS, find_core
from .engines.libretro import LibretroEngine
from .library import console_of, list_games, resolve_game, state_filename
from .hardware import get_hardware_info
from .rpcs3 import inspect_rpcs3
from .session import GameSession

ROOT = Path(__file__).resolve().parents[2]
GAMES_DIR = Path(os.environ.get("MV_GAMES", ROOT / "games"))
BIOS_DIR = Path(os.environ.get("MV_BIOS", ROOT / "bios"))
SAVES_DIR = Path(os.environ.get("MV_SAVES", ROOT / "saves"))
CORES_DIRS = [Path(os.environ.get("MV_CORES", ROOT / "cores"))] + [Path(d) for d in SYSTEM_DIRS]
WEB_DIR = ROOT / "web"
JPEG_QUALITY = int(os.environ.get("MV_JPEG_QUALITY", "80"))

app = FastAPI(title="MULTIVERSE", version="0.1.0")

# Un seul joueur à la fois en V1 : un cœur libretro ne fait tourner qu'un jeu par processus.
busy = False


@app.get("/api/health")
def health():
    return {"status": "ok", "version": app.version}


@app.get("/api/system")
def system_info():
    """Informations matérielles et état de détection RPCS3."""
    return {"hardware": get_hardware_info(), "ps3": inspect_rpcs3()}


@app.get("/api/games")
def games():
    items = list_games(GAMES_DIR)
    for game in items:
        game["playable"] = find_core(game["console"], CORES_DIRS) is not None
    return {"games": items}


@app.websocket("/ws/play/{game_id:path}")
async def play(websocket: WebSocket, game_id: str):
    global busy
    await websocket.accept()

    async def refuse(message):
        await websocket.send_text(json.dumps({"event": "error", "message": message}))
        await websocket.close()

    path = resolve_game(GAMES_DIR, game_id)
    if path is None:
        return await refuse("Jeu introuvable")
    console = console_of(path)
    core = find_core(console, CORES_DIRS)
    if core is None:
        return await refuse(f"Aucun cœur libretro trouvé pour {console} : mets-en un dans cores/ (voir le README)")
    if busy:
        return await refuse("Un joueur est déjà en train de jouer")

    busy = True

    def make_engine():
        (SAVES_DIR / "core").mkdir(parents=True, exist_ok=True)
        engine = LibretroEngine(core, BIOS_DIR, SAVES_DIR / "core")
        engine.load(path)
        return engine

    async def receive():
        try:
            return await websocket.receive_text()
        except (WebSocketDisconnect, RuntimeError, KeyError):
            return None

    session = GameSession(make_engine, SAVES_DIR / "states" / state_filename(game_id), JPEG_QUALITY)
    try:
        await session.run(websocket.send_bytes, websocket.send_text, receive)
    finally:
        busy = False
        try:
            await websocket.close()
        except Exception:  # noqa: BLE001 : déjà fermée
            pass


# La page web est servie à la racine, après les routes de l'API.
if WEB_DIR.is_dir():
    app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
