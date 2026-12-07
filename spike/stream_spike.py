#!/usr/bin/env python3
"""Test de faisabilité, partie diffusion : image, son et touches entre un serveur et un navigateur.

Le moteur est FACTICE (damier qui défile, carré qui bouge, tonalité). Ce test ne prouve pas
libretro : il prouve que le chemin « images JPEG + son PCM par WebSocket, touches en retour »
tient la cadence dans un vrai navigateur.

Lancer :
    pip install pillow numpy
    python3 spike/stream_spike.py            # puis ouvrir http://127.0.0.1:8765
    python3 spike/stream_spike.py --host 0.0.0.0   # pour y accéder depuis un autre appareil

Serveur WebSocket écrit à la main (bibliothèque standard seulement) pour ne rien installer de plus.
"""
import argparse
import base64
import hashlib
import io
import math
import socket
import struct
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
from PIL import Image

W, H, FPS = 256, 240, 60          # taille d'écran NES
RATE = 48000
SAMPLES = RATE // FPS              # 800 échantillons par image
JPEG_QUALITY = 80
GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
PAGE = Path(__file__).with_name("stream_spike.html")

MSG_VIDEO, MSG_AUDIO = 1, 2


class SyntheticEngine:
    """Stand-in d'un moteur : produit une image et le son qui va avec, à chaque appel."""

    def __init__(self):
        self.t = 0
        self.phase = 0.0
        self.pressed = False
        self.cols = np.arange(W)[None, :]
        self.rows = np.arange(H)[:, None]

    def run_frame(self):
        self.t += 1
        shift = (self.t * 2) % 32
        checker = ((((self.cols + shift) // 16) + (self.rows // 16)) % 2 * 50 + 20).astype(np.uint8)
        img = np.repeat(checker[..., None], 3, axis=2)
        x = int(W / 2 + (W / 2 - 24) * math.sin(self.t / 40))
        y = int(H / 2 + (H / 2 - 24) * math.sin(self.t / 27))
        img[y - 12:y + 12, x - 12:x + 12] = (230, 100, 60) if self.pressed else (240, 240, 240)

        freq = 880.0 if self.pressed else 440.0
        n = np.arange(SAMPLES)
        pcm = (np.sin(self.phase + 2 * math.pi * freq * n / RATE) * 0.15 * 32767).astype("<i2")
        self.phase = (self.phase + 2 * math.pi * freq * SAMPLES / RATE) % (2 * math.pi)
        return img, pcm.tobytes()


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

        engine = SyntheticEngine()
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
                        text = data.decode()
                        if text == "d":
                            engine.pressed = True
                        elif text == "u":
                            engine.pressed = False
            except (EOFError, OSError):
                pass
            finally:
                alive.clear()

        threading.Thread(target=reader, daemon=True).start()

        seq = 0
        next_t = time.perf_counter()
        window_start = next_t
        window_frames = window_bytes = 0
        window_enc = 0.0
        try:
            while alive.is_set():
                img, pcm = engine.run_frame()
                t0 = time.perf_counter()
                buf = io.BytesIO()
                Image.fromarray(img).save(buf, format="JPEG", quality=JPEG_QUALITY)
                jpeg = buf.getvalue()
                window_enc += time.perf_counter() - t0
                send(2, bytes([MSG_VIDEO]) + struct.pack(">IB", seq, 1 if engine.pressed else 0) + jpeg)
                send(2, bytes([MSG_AUDIO]) + pcm)
                seq += 1
                window_frames += 1
                window_bytes += len(jpeg) + len(pcm)

                next_t += 1 / FPS
                delay = next_t - time.perf_counter()
                if delay > 0:
                    time.sleep(delay)
                elif delay < -0.1:
                    next_t = time.perf_counter()

                now = time.perf_counter()
                if now - window_start >= 2:
                    el = now - window_start
                    print(
                        f"serveur : {window_frames / el:5.1f} i/s | encodage JPEG {window_enc / window_frames * 1000:4.1f} ms"
                        f" | {window_bytes / el / 1024:6.0f} ko/s",
                        flush=True,
                    )
                    window_start, window_frames, window_bytes, window_enc = now, 0, 0, 0.0
        except OSError:
            pass
        finally:
            alive.clear()


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    server.daemon_threads = True
    print(f"Test de diffusion sur http://{args.host}:{args.port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
