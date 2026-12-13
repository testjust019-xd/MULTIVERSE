"""API MULTIVERSE : sessions libretro, informations système et lancement PS3 local."""
import ipaddress
import json
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from fastapi.staticfiles import StaticFiles

from .cores import SYSTEM_DIRS, find_core
from .engines.libretro import LibretroEngine
from .library import console_of, list_games, resolve_game, state_filename
from .hardware import get_hardware_info
from .rpcs3 import inspect_rpcs3
from .rpcs3_manager import manager as rpcs3_manager
from .session import GameSession
from .progress import get_profile, get_game_progress, record_session
from .catalog import list_catalog
from .consoles import list_console_status
from .external_consoles import list_external_console_status
from .external_engines import list_engine_status, manager as external_engine_manager

ROOT = Path(__file__).resolve().parents[2]
GAMES_DIR = Path(os.environ.get("MV_GAMES", ROOT / "games"))
BIOS_DIR = Path(os.environ.get("MV_BIOS", ROOT / "bios"))
SAVES_DIR = Path(os.environ.get("MV_SAVES", ROOT / "saves"))
PROGRESS_DB = Path(os.environ.get("MV_PROGRESS_DB", ROOT / "data" / "progress.sqlite3"))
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


class Ps3LaunchRequest(BaseModel):
    game_path: str
    executable: str | None = None


class ExternalLaunchRequest(BaseModel):
    game_path: str


def _require_local_ps3_launch(request: Request):
    """Bloque le lancement RPCS3 depuis le réseau et exige une activation explicite."""
    host = request.client.host if request.client else ""
    try:
        is_loopback = ipaddress.ip_address(host).is_loopback
    except ValueError:
        is_loopback = host == "localhost"
    if not is_loopback:
        raise HTTPException(status_code=403, detail="Le lancement PS3 est réservé à cette machine.")
    if os.environ.get("MV_ENABLE_PS3_LAUNCH") != "1":
        raise HTTPException(status_code=403, detail="Active explicitement MV_ENABLE_PS3_LAUNCH=1 pour autoriser le lancement PS3.")


def _require_local_external_launch(request: Request):
    """Réserve les lancements externes à la machine locale et au mode opt-in."""
    host = request.client.host if request.client else ""
    try:
        is_loopback = ipaddress.ip_address(host).is_loopback
    except ValueError:
        is_loopback = host == "localhost"
    if not is_loopback:
        raise HTTPException(status_code=403, detail="Le lancement externe est réservé à cette machine.")
    if os.environ.get("MV_ENABLE_EXTERNAL_LAUNCH") != "1":
        raise HTTPException(status_code=403, detail="Active explicitement MV_ENABLE_EXTERNAL_LAUNCH=1 pour autoriser les lancements externes.")


@app.get("/api/external-engines")
def external_engine_status():
    return {"engines": list_engine_status()}


@app.get("/api/external-engines/{engine_id}/status")
def external_engine_process_status(engine_id: str):
    try:
        return external_engine_manager.status(engine_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/external-engines/{engine_id}/launch")
def launch_external_game(engine_id: str, payload: ExternalLaunchRequest, request: Request):
    _require_local_external_launch(request)
    try:
        return external_engine_manager.start(engine_id, payload.game_path)
    except (ValueError, FileNotFoundError, RuntimeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"Impossible de démarrer le moteur externe : {exc}") from exc


@app.post("/api/external-engines/{engine_id}/stop")
def stop_external_game(engine_id: str, request: Request):
    _require_local_external_launch(request)
    try:
        return external_engine_manager.stop(engine_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"Impossible d’arrêter le moteur externe : {exc}") from exc


@app.get("/api/ps3/status")
def ps3_status():
    return {
        "enabled": os.environ.get("MV_ENABLE_PS3_LAUNCH") == "1",
        "installation": inspect_rpcs3(),
        **rpcs3_manager.status(),
    }


@app.post("/api/ps3/launch")
def launch_ps3(payload: Ps3LaunchRequest, request: Request):
    _require_local_ps3_launch(request)
    try:
        return rpcs3_manager.start(payload.game_path, payload.executable)
    except (ValueError, FileNotFoundError, RuntimeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"Impossible de démarrer RPCS3 : {exc}") from exc


@app.post("/api/ps3/stop")
def stop_ps3(request: Request):
    _require_local_ps3_launch(request)
    try:
        return rpcs3_manager.stop()
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"Impossible d’arrêter RPCS3 : {exc}") from exc


@app.get("/api/profile")
def player_profile():
    """Profil global XP du joueur local."""
    return get_profile(PROGRESS_DB)


@app.get("/api/progress")
def game_progress():
    """Progression XP détaillée par jeu."""
    return {"games": get_game_progress(PROGRESS_DB)}


@app.get("/api/consoles")
def console_status():
    """Registre des consoles et détection des cœurs Libretro installés."""
    return {"consoles": list_console_status(CORES_DIRS), "external_consoles": list_external_console_status(), "external_engines": list_engine_status(), "ps3": inspect_rpcs3()}


@app.get("/api/catalog")
def game_catalog():
    """Catalogue de découverte, séparé de la bibliothèque installée."""
    return {"games": list_catalog()}


@app.get("/api/games")
def games():
    items = list_games(GAMES_DIR)
    for game in items:
        core = find_core(game["console"], CORES_DIRS)
        game["playable"] = core is not None  # cœur trouvé ; le format est contrôlé au chargement
        game["core"] = core.name if core else None
        game["launch_status"] = "core_detected" if core else "core_missing"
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
        try:
            if session.started_at is not None:
                record_session(PROGRESS_DB, game_id, path.stem, console, session.elapsed_seconds)
        finally:
            busy = False
        try:
            await websocket.close()
        except Exception:  # noqa: BLE001 : déjà fermée
            pass


# La page web est servie à la racine, après les routes de l'API.
if WEB_DIR.is_dir():
    app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
