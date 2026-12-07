"""Coeur de MULTIVERSE (V1) : API et service de la page web."""
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, WebSocket
from fastapi.staticfiles import StaticFiles

from .library import list_games, resolve_game

ROOT = Path(__file__).resolve().parents[2]
GAMES_DIR = Path(os.environ.get("MV_GAMES", ROOT / "games"))
WEB_DIR = ROOT / "web"

app = FastAPI(title="MULTIVERSE", version="0.1.0")


@app.get("/api/health")
def health():
    return {"status": "ok", "version": app.version}


@app.get("/api/games")
def games():
    return {"games": list_games(GAMES_DIR)}


@app.websocket("/ws/play/{game_id:path}")
async def play(websocket: WebSocket, game_id: str):
    """Session de jeu. Pour l'instant : vérifie le jeu et répond que le moteur n'existe pas encore."""
    await websocket.accept()
    if resolve_game(GAMES_DIR, game_id) is None:
        await websocket.send_json({"error": "jeu introuvable"})
    else:
        await websocket.send_json({"error": "moteur pas encore écrit (voir docs/V1.md)"})
    await websocket.close()


# La page web est servie à la racine, après les routes de l'API.
if WEB_DIR.is_dir():
    app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
