"""Session de jeu : fait tourner un moteur et parle au navigateur. Indépendante du serveur web.

Le serveur web (main.py) ne fait que brancher trois fonctions : envoyer des octets, envoyer du texte,
recevoir du texte. Toute la logique est ici pour pouvoir la tester sans navigateur.

Protocole (le même que spike/stream_spike.py) :
  serveur -> navigateur, octets :
    image : [1][numéro u32][touche appuyée u8][JPEG]
    son   : [2][fréquence u32][canaux u8][PCM 16 bits entrelacé]
  serveur -> navigateur, texte (JSON) : {"event": "started" | "saved" | "loaded" | "error", ...}
  navigateur -> serveur, texte :
    "b:<touche>:<0 ou 1>"   touche appuyée ou relâchée (noms dans BUTTONS)
    "save" / "load"         sauvegarder / recharger l'état du jeu
"""
import asyncio
import io
import json
import struct
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

from .engines.base import BUTTONS

MSG_VIDEO, MSG_AUDIO = 1, 2


def encode_jpeg(frame, quality):
    buf = io.BytesIO()
    Image.frombytes("RGB", (frame.width, frame.height), frame.rgb).save(buf, format="JPEG", quality=quality)
    return buf.getvalue()


class GameSession:
    def __init__(self, engine_factory, state_path, jpeg_quality=80):
        self.engine_factory = engine_factory
        self.state_path = Path(state_path)
        self.jpeg_quality = jpeg_quality
        self.started_at = None
        self.elapsed_seconds = 0

    async def run(self, send_bytes, send_text, receive):
        """Joue jusqu'à ce que le navigateur se déconnecte (receive() retourne None) ou qu'une erreur survienne."""
        loop = asyncio.get_running_loop()
        # Un seul fil pour tous les appels au moteur : un cœur libretro n'est pas fait pour être appelé de partout.
        pool = ThreadPoolExecutor(max_workers=1)

        def in_pool(fn, *args):
            return loop.run_in_executor(pool, fn, *args)

        async def event(name, **fields):
            await send_text(json.dumps({"event": name, **fields}))

        engine = None
        try:
            try:
                engine = await in_pool(self.engine_factory)
            except Exception as err:  # noqa: BLE001 : cœur absent, jeu refusé, etc. : on le dit au navigateur
                await event("error", message=f"Impossible de lancer le jeu : {err}")
                return
            self.started_at = time.monotonic()
            await event("started", fps=engine.fps)

            buttons = {}
            stop = asyncio.Event()

            async def receiver():
                try:
                    while True:
                        message = await receive()
                        if message is None:
                            return
                        parts = message.split(":")
                        if len(parts) == 3 and parts[0] == "b" and parts[1] in BUTTONS:
                            buttons[parts[1]] = parts[2] == "1"
                            engine.set_input(dict(buttons))
                        elif message == "save":
                            await self._save(engine, in_pool, event)
                        elif message == "load":
                            await self._load(engine, in_pool, event)
                finally:
                    stop.set()

            def tick():
                frame = engine.run_frame()
                return frame, encode_jpeg(frame, self.jpeg_quality)

            async def player():
                seq = 0
                interval = 1 / engine.fps
                next_t = time.perf_counter()
                while not stop.is_set():
                    frame, jpeg = await in_pool(tick)
                    flag = 1 if any(buttons.values()) else 0
                    await send_bytes(bytes([MSG_VIDEO]) + struct.pack(">IB", seq, flag) + jpeg)
                    if frame.audio:
                        await send_bytes(bytes([MSG_AUDIO]) + struct.pack(">IB", frame.sample_rate, frame.channels)
                                         + frame.audio)
                    seq += 1
                    next_t += interval
                    delay = next_t - time.perf_counter()
                    if delay > 0:
                        await asyncio.sleep(delay)
                    elif delay < -0.1:
                        next_t = time.perf_counter()

            tasks = [asyncio.ensure_future(receiver()), asyncio.ensure_future(player())]
            try:
                await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            finally:
                stop.set()
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
        finally:
            if self.started_at is not None:
                self.elapsed_seconds = max(0, int(time.monotonic() - self.started_at))
            if engine is not None:
                try:
                    await in_pool(engine.close)
                except Exception:  # noqa: BLE001
                    pass
            pool.shutdown(wait=False)

    async def _save(self, engine, in_pool, event):
        try:
            state = await in_pool(engine.save_state)
            self.state_path.parent.mkdir(parents=True, exist_ok=True)
            self.state_path.write_bytes(state)
            await event("saved", bytes=len(state))
        except Exception as err:  # noqa: BLE001
            await event("error", message=f"Sauvegarde impossible : {err}")

    async def _load(self, engine, in_pool, event):
        if not self.state_path.is_file():
            await event("error", message="Aucune sauvegarde pour ce jeu")
            return
        try:
            await in_pool(engine.load_state, self.state_path.read_bytes())
            await event("loaded")
        except Exception as err:  # noqa: BLE001
            await event("error", message=f"Chargement impossible : {err}")
