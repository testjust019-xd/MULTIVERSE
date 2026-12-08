#!/usr/bin/env python3
"""Test de faisabilité, partie diffusion : image, son et touches entre un serveur et un navigateur.

Deux modes :
  - sans option : moteur FACTICE (damier, carré, tonalité). Prouve le chemin de diffusion.
  - avec --core et --rom : vrai cœur libretro (core/app/engines/libretro.py).

Lancer (Linux) :
    pip install pillow numpy
    python3 spike/stream_spike.py                                   # moteur factice
    python3 spike/stream_spike.py --core /chemin/fceumm_libretro.so --rom /chemin/jeu.nes
puis ouvrir http://127.0.0.1:8765, cliquer sur Démarrer.

Touches : flèches, X = A, Z = B, S = X, A = Y, Entrée = Start, Maj = Select, Q = L, W = R.
Serveur WebSocket écrit à la main (bibliothèque standard) pour ne rien installer de plus.
Un seul joueur à la fois : un cœur libretro ne sait faire tourner qu'un jeu par processus.
"""
import argparse
import base64
import hashlib
import io
import math
import socket
import struct
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core"))
from app.engines.base import BUTTONS, Frame  # noqa: E402

W, H = 256, 240                    # taille d'écran NES (moteur factice)
RATE = 48000
JPEG_QUALITY = 80
GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
PAGE = Path(__file__).with_name("stream_spike.html")

MSG_VIDEO, MSG_AUDIO = 1, 2
ENGINE_LOCK = threading.Lock()
make_engine = None                 # fabrique de moteur, définie dans main()


class SyntheticEngine:
    """Moteur factice : produit une image et le son qui va avec, à chaque appel."""

    fps = 60.0

    def __init__(self):
        self.t = 0
        self.phase = 0.0
        self.pressed = False
        self.cols = np.arange(W)[None, :]
        self.rows = np.arange(H)[:, None]

    def set_input(self, state):
        self.pressed = any(state.values())

    def run_frame(self):
        self.t += 1
        shift = (self.t * 2) % 32
        checker = ((((self.cols + shift) // 16) + (self.rows // 16)) % 2 * 50 + 20).astype(np.uint8)
        img = np.repeat(checker[..., None], 3, axis=2)
        x = int(W / 2 + (W / 2 - 24) * math.sin(self.t / 40))
        y = int(H / 2 + (H / 2 - 24) * math.sin(self.t / 27))
        img[y - 12:y + 12, x - 12:x + 12] = (230, 100, 60) if self.pressed else (240, 240, 240)

        samples = int(RATE / self.fps)
        freq = 880.0 if self.pressed else 440.0
        pcm = (np.sin(self.phase + 2 * math.pi * freq * np.arange(samples) / RATE) * 0.15 * 32767).astype("<i2")
        self.phase = (self.phase + 2 * math.pi * freq * samples / RATE) % (2 * math.pi)
        return Frame(W, H, img.tobytes(), pcm.tobytes(), RATE, 1)

    def close(self):
        pass


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path.startswith("/ws") and self.headers.get("Upgrade", "").lower() == "websocket":
            return self.websocket()
        if self.path.split("?")[0] in ("/", "/index.html"):
            body = PAGE.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_error(404)

    def websocket(self):
        key = self.headers["Sec-WebSocket-Key"]
        accept = base64.b64encode(hashlib.sha1((key + GUID).encode()).digest()).decode()
        self.send_response(101)
        self.send_header("Upgrade", "websocket")
        self.send_header("Connection", "Upgrade")
        self.send_header("Sec-WebSocket-Accept", accept)
        self.end_headers()
        self.close_connection = True
        sock = self.connection
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

        lock = threading.Lock()
        alive = threading.Event()
        alive.set()

        def send(opcode, payload):
            n = len(payload)
            if n < 126:
                header = bytes([0x80 | opcode, n])
            elif n < 65536:
                header = bytes([0x80 | opcode, 126]) + struct.pack(">H", n)
            else:
                header = bytes([0x80 | opcode, 127]) + struct.pack(">Q", n)
            with lock:
                sock.sendall(header + payload)

        if not ENGINE_LOCK.acquire(blocking=False):
            print("refusé : un joueur est déjà connecté", flush=True)
            try:
                send(8, b"")
            except OSError:
                pass
            return
        engine = None
        buttons = {}
        try:
            engine = make_engine()

            def read_exact(n):
                data = self.rfile.read(n)
                if len(data) < n:
                    raise EOFError
                return data

            def reader():
                try:
                    while alive.is_set():
                        b0, b1 = read_exact(2)
                        op, masked, ln = b0 & 0x0F, b1 & 0x80, b1 & 0x7F
                        if ln == 126:
                            ln = struct.unpack(">H", read_exact(2))[0]
                        elif ln == 127:
                            ln = struct.unpack(">Q", read_exact(8))[0]
                        mask = read_exact(4) if masked else b""
                        data = read_exact(ln) if ln else b""
                        if masked:
                            data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
                        if op == 8:
                            break
                        if op == 9:
                            send(10, data)
                        elif op == 1:
                            parts = data.decode().split(":")  # « b:<touche>:<0 ou 1> »
                            if len(parts) == 3 and parts[0] == "b" and parts[1] in BUTTONS:
                                buttons[parts[1]] = parts[2] == "1"
                                engine.set_input(dict(buttons))
                except (EOFError, OSError):
                    pass
                finally:
                    alive.clear()

            threading.Thread(target=reader, daemon=True).start()

            seq = 0
            interval = 1 / engine.fps
            next_t = time.perf_counter()
            window_start = next_t
            window_frames = window_bytes = 0
            window_enc = window_run = 0.0
            while alive.is_set():
                t0 = time.perf_counter()
                frame = engine.run_frame()
                t1 = time.perf_counter()
                buf = io.BytesIO()
                Image.frombytes("RGB", (frame.width, frame.height), frame.rgb).save(
                    buf, format="JPEG", quality=JPEG_QUALITY)
                jpeg = buf.getvalue()
                t2 = time.perf_counter()
                window_run += t1 - t0
                window_enc += t2 - t1
                flag = 1 if any(buttons.values()) else 0
                send(2, bytes([MSG_VIDEO]) + struct.pack(">IB", seq, flag) + jpeg)
                if frame.audio:
                    send(2, bytes([MSG_AUDIO]) + struct.pack(">IB", frame.sample_rate, frame.channels) + frame.audio)
                seq += 1
                window_frames += 1
                window_bytes += len(jpeg) + len(frame.audio)

                next_t += interval
                delay = next_t - time.perf_counter()
                if delay > 0:
                    time.sleep(delay)
                elif delay < -0.1:
                    next_t = time.perf_counter()

                now = time.perf_counter()
                if now - window_start >= 2:
                    el = now - window_start
                    print(
                        f"serveur : {window_frames / el:5.1f} i/s | moteur {window_run / window_frames * 1000:5.2f} ms"
                        f" | JPEG {window_enc / window_frames * 1000:4.1f} ms | {window_bytes / el / 1024:6.0f} ko/s",
                        flush=True,
                    )
                    window_start, window_frames, window_bytes, window_enc, window_run = now, 0, 0, 0.0, 0.0
        except OSError:
            pass
        except Exception as err:  # noqa: BLE001 : on veut voir toute erreur du moteur
            print(f"erreur moteur : {err!r}", flush=True)
        finally:
            alive.clear()
            if engine is not None:
                try:
                    engine.close()
                except Exception:  # noqa: BLE001
                    pass
            ENGINE_LOCK.release()


def main():
    global make_engine, JPEG_QUALITY
    parser = argparse.ArgumentParser(description="Test de diffusion image, son et touches.")
    parser.add_argument("--jpeg-quality", type=int, default=JPEG_QUALITY,
                        help="qualité JPEG de 1 à 95 : plus bas = moins de débit, image moins nette")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--core", help="cœur libretro (.so)")
    parser.add_argument("--rom", help="jeu à charger avec le cœur")
    parser.add_argument("--system-dir", default=".", help="dossier des BIOS que le cœur peut demander")
    parser.add_argument("--save-dir", default=".", help="dossier des sauvegardes internes du cœur")
    args = parser.parse_args()
    JPEG_QUALITY = max(1, min(95, args.jpeg_quality))

    if bool(args.core) != bool(args.rom):
        parser.error("--core et --rom vont ensemble")
    if args.core:
        from app.engines.libretro import LibretroEngine

        def make_engine():
            engine = LibretroEngine(args.core, args.system_dir, args.save_dir)
            engine.load(Path(args.rom))
            return engine

        probe = make_engine()  # échoue tout de suite si le cœur ou le jeu ne vont pas
        print(f"cœur chargé : {args.core} | {probe.base_size[0]}x{probe.base_size[1]} | "
              f"{probe.fps:.3f} i/s | son {probe.sample_rate:.0f} Hz", flush=True)
        probe.close()
    else:
        make_engine = SyntheticEngine

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    server.daemon_threads = True
    print(f"Test de diffusion sur http://{args.host}:{args.port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
