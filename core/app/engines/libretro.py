"""Moteur libretro : le seul moteur de la V1.

Charge un cœur libretro (un fichier .so) avec ctypes et lui fournit les fonctions
dont il a besoin : image, son, entrées. Un cœur est une bibliothèque globale : un seul
jeu à la fois par processus.

Écrit d'après l'interface libretro (libretro.h). Testé avec un faux cœur compilé en C
(core/tests/fake_core.c) ; à valider avec un vrai cœur NES sur ta machine.
"""
import ctypes as C
import struct
from pathlib import Path

import numpy as np

from .base import Engine, Frame

RETRO_API_VERSION = 1
DEVICE_JOYPAD = 1
JOYPAD_MASK_ID = 256

# Identifiants des touches de la manette libretro (RETRO_DEVICE_ID_JOYPAD_*).
JOYPAD_IDS = {
    "b": 0, "y": 1, "select": 2, "start": 3, "up": 4, "down": 5, "left": 6, "right": 7,
    "a": 8, "x": 9, "l": 10, "r": 11, "l2": 12, "r2": 13, "l3": 14, "r3": 15,
}
ID_TO_NAME = {v: k for k, v in JOYPAD_IDS.items()}

# Commandes de l'environnement libretro que l'on sait traiter (RETRO_ENVIRONMENT_*).
ENV_SET_PERFORMANCE_LEVEL = 8
ENV_GET_SYSTEM_DIRECTORY = 9
ENV_SET_PIXEL_FORMAT = 10
ENV_SET_INPUT_DESCRIPTORS = 11
ENV_GET_CAN_DUPE = 3
ENV_SET_VARIABLES = 16
ENV_GET_VARIABLE_UPDATE = 17
ENV_SET_SUPPORT_NO_GAME = 18
ENV_GET_SAVE_DIRECTORY = 31
ENV_SET_SYSTEM_AV_INFO = 32
ENV_SET_CONTROLLER_INFO = 35
ENV_SET_GEOMETRY = 37

PIXEL_0RGB1555, PIXEL_XRGB8888, PIXEL_RGB565 = 0, 1, 2


class GameInfo(C.Structure):
    _fields_ = [("path", C.c_char_p), ("data", C.c_void_p), ("size", C.c_size_t), ("meta", C.c_char_p)]


class SystemInfo(C.Structure):
    _fields_ = [
        ("library_name", C.c_char_p), ("library_version", C.c_char_p), ("valid_extensions", C.c_char_p),
        ("need_fullpath", C.c_bool), ("block_extract", C.c_bool),
    ]


class Geometry(C.Structure):
    _fields_ = [
        ("base_width", C.c_uint), ("base_height", C.c_uint),
        ("max_width", C.c_uint), ("max_height", C.c_uint), ("aspect_ratio", C.c_float),
    ]


class Timing(C.Structure):
    _fields_ = [("fps", C.c_double), ("sample_rate", C.c_double)]


class AvInfo(C.Structure):
    _fields_ = [("geometry", Geometry), ("timing", Timing)]


ENV_CB = C.CFUNCTYPE(C.c_bool, C.c_uint, C.c_void_p)
VIDEO_CB = C.CFUNCTYPE(None, C.c_void_p, C.c_uint, C.c_uint, C.c_size_t)
AUDIO_CB = C.CFUNCTYPE(None, C.c_int16, C.c_int16)
AUDIO_BATCH_CB = C.CFUNCTYPE(C.c_size_t, C.c_void_p, C.c_size_t)
POLL_CB = C.CFUNCTYPE(None)
INPUT_CB = C.CFUNCTYPE(C.c_int16, C.c_uint, C.c_uint, C.c_uint, C.c_uint)


def extension_supported(valid_extensions, extension):
    """Vérifie l'extension contre la liste déclarée par le cœur libretro."""
    if not valid_extensions:
        return True  # certains cœurs ne publient pas cette métadonnée
    declared = {
        "." + item.strip().lower().lstrip(".")
        for item in valid_extensions.split("|")
        if item.strip()
    }
    return extension.lower() in declared


def convert_to_rgb(raw, width, height, pitch, fmt):
    """Convertit l'image brute d'un cœur en octets RGB (3 par pixel), en ignorant le bourrage de fin de ligne."""
    if fmt == PIXEL_XRGB8888:
        px = np.frombuffer(raw, np.uint8).reshape(height, pitch // 4, 4)[:, :width, :]
        return np.ascontiguousarray(px[:, :, 2::-1]).tobytes()  # octets en mémoire : B, G, R, X
    px = np.frombuffer(raw, "<u2").reshape(height, pitch // 2)[:, :width].astype(np.uint16)
    if fmt == PIXEL_RGB565:
        r, g, b = (px >> 11) & 31, (px >> 5) & 63, px & 31
        r8, g8, b8 = (r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2)
    else:  # 0RGB1555
        r, g, b = (px >> 10) & 31, (px >> 5) & 31, px & 31
        r8, g8, b8 = (r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2)
    return np.stack([r8, g8, b8], axis=-1).astype(np.uint8).tobytes()


class LibretroEngine(Engine):
    name = "libretro"
    consoles = frozenset({
        "NES", "FDS", "SG-1000", "Pokémon Mini", "SNES", "Game Boy",
        "Game Boy Color", "GBA", "Nintendo DS", "Virtual Boy", "PlayStation",
        "PSP", "Nintendo 64", "Mega Drive", "Master System", "Game Gear",
        "Atari 2600", "Atari 5200", "Atari 7800", "Atari Lynx", "Atari Jaguar",
        "Vectrex", "ColecoVision", "Intellivision", "MSX", "ZX Spectrum",
        "Commodore 64", "PC Engine", "WonderSwan", "WonderSwan Color",
        "Neo Geo Pocket", "Neo Geo Pocket Color", "Dreamcast",
    })

    def __init__(self, core_path, system_dir=None, save_dir=None):
        self.core_path = Path(core_path)
        self._system_dir = str(system_dir or ".").encode()
        self._save_dir = str(save_dir or ".").encode()
        self._lib = None
        self._loaded = False
        self._fmt = PIXEL_RGB565  # valeur par défaut de libretro
        self._frame = None  # (largeur, hauteur, rgb) de la dernière image reçue
        self._audio = bytearray()
        self._pressed = set()
        self.fps = 60.0
        self.sample_rate = 48000.0
        self.base_size = (1, 1)
        self._game_buffer = None
        self._game_path = b""
        # Les fonctions de rappel doivent rester référencées, sinon ctypes les libère.
        self._env_cb = ENV_CB(self._on_environment)
        self._video_cb = VIDEO_CB(self._on_video)
        self._audio_cb = AUDIO_CB(self._on_audio_sample)
        self._audio_batch_cb = AUDIO_BATCH_CB(self._on_audio_batch)
        self._poll_cb = POLL_CB(lambda: None)
        self._input_cb = INPUT_CB(self._on_input_state)

    # --- fonctions de rappel appelées par le cœur -------------------------------------------

    def _on_environment(self, cmd, data):
        try:
            if cmd == ENV_SET_PIXEL_FORMAT:
                fmt = C.cast(data, C.POINTER(C.c_uint))[0]
                if fmt in (PIXEL_0RGB1555, PIXEL_XRGB8888, PIXEL_RGB565):
                    self._fmt = fmt
                    return True
                return False
            if cmd == ENV_GET_CAN_DUPE:
                C.cast(data, C.POINTER(C.c_bool))[0] = True
                return True
            if cmd == ENV_GET_SYSTEM_DIRECTORY:
                C.cast(data, C.POINTER(C.c_char_p))[0] = self._system_dir
                return True
            if cmd == ENV_GET_SAVE_DIRECTORY:
                C.cast(data, C.POINTER(C.c_char_p))[0] = self._save_dir
                return True
            if cmd == ENV_GET_VARIABLE_UPDATE:
                C.cast(data, C.POINTER(C.c_bool))[0] = False
                return True
            if cmd == ENV_SET_SYSTEM_AV_INFO:
                info = C.cast(data, C.POINTER(AvInfo))[0]
                self.fps, self.sample_rate = info.timing.fps, info.timing.sample_rate
                return True
            if cmd in (ENV_SET_GEOMETRY, ENV_SET_PERFORMANCE_LEVEL, ENV_SET_INPUT_DESCRIPTORS,
                       ENV_SET_VARIABLES, ENV_SET_SUPPORT_NO_GAME, ENV_SET_CONTROLLER_INFO):
                return True
        except Exception:
            return False
        return False  # commande inconnue : le cœur se rabat sur ses valeurs par défaut

    def _on_video(self, data, width, height, pitch):
        if not data:  # le cœur répète la dernière image : on garde l'ancienne
            return
        raw = C.string_at(data, pitch * height)
        self._frame = (width, height, convert_to_rgb(raw, width, height, pitch, self._fmt))

    def _on_audio_sample(self, left, right):
        self._audio += struct.pack("<hh", left, right)

    def _on_audio_batch(self, data, frames):
        if frames:
            self._audio += C.string_at(data, frames * 4)  # 2 canaux x 2 octets
        return frames

    def _on_input_state(self, port, device, index, button_id):
        if port != 0 or device != DEVICE_JOYPAD:
            return 0
        if button_id == JOYPAD_MASK_ID:
            return sum(1 << i for i, name in ID_TO_NAME.items() if name in self._pressed)
        return 1 if ID_TO_NAME.get(button_id) in self._pressed else 0

    # --- interface Moteur --------------------------------------------------------------------

    def load(self, game_path: Path) -> None:
        lib = C.CDLL(str(self.core_path))
        lib.retro_api_version.restype = C.c_uint
        if lib.retro_api_version() != RETRO_API_VERSION:
            raise RuntimeError(f"{self.core_path.name} n'est pas un cœur libretro compatible")
        lib.retro_load_game.argtypes = [C.POINTER(GameInfo)]
        lib.retro_load_game.restype = C.c_bool
        lib.retro_get_system_info.argtypes = [C.POINTER(SystemInfo)]
        lib.retro_get_system_av_info.argtypes = [C.POINTER(AvInfo)]
        lib.retro_serialize_size.restype = C.c_size_t
        lib.retro_serialize.argtypes = [C.c_void_p, C.c_size_t]
        lib.retro_serialize.restype = C.c_bool
        lib.retro_unserialize.argtypes = [C.c_void_p, C.c_size_t]
        lib.retro_unserialize.restype = C.c_bool
        self._lib = lib

        lib.retro_set_environment(self._env_cb)
        lib.retro_set_video_refresh(self._video_cb)
        lib.retro_set_audio_sample(self._audio_cb)
        lib.retro_set_audio_sample_batch(self._audio_batch_cb)
        lib.retro_set_input_poll(self._poll_cb)
        lib.retro_set_input_state(self._input_cb)
        lib.retro_init()

        sysinfo = SystemInfo()
        lib.retro_get_system_info(C.byref(sysinfo))
        game_path = Path(game_path)
        valid_extensions = (sysinfo.valid_extensions or b"").decode("ascii", errors="ignore")
        if not extension_supported(valid_extensions, game_path.suffix):
            lib.retro_deinit()
            self._lib = None
            declared = ", ".join("." + item for item in valid_extensions.split("|") if item)
            raise RuntimeError(
                f"Le cœur {self.core_path.name} ne déclare pas le format "
                f"{game_path.suffix or '(sans extension)'}. Formats annoncés : "
                f"{declared or 'non renseignés'}."
            )
        self._game_path = str(game_path).encode()
        info = GameInfo(path=self._game_path, data=None, size=0, meta=None)
        if not sysinfo.need_fullpath:  # le cœur veut le contenu du fichier, pas son chemin
            content = game_path.read_bytes()
            self._game_buffer = (C.c_char * len(content)).from_buffer_copy(content)
            info.data = C.cast(self._game_buffer, C.c_void_p)
            info.size = len(content)
        if not lib.retro_load_game(C.byref(info)):
            lib.retro_deinit()
            raise RuntimeError(f"Le cœur a refusé le jeu {game_path.name}")
        self._loaded = True

        av = AvInfo()
        lib.retro_get_system_av_info(C.byref(av))
        self.fps = av.timing.fps or 60.0
        self.sample_rate = av.timing.sample_rate or 48000.0
        self.base_size = (av.geometry.base_width, av.geometry.base_height)

    def run_frame(self) -> Frame:
        self._audio = bytearray()
        self._lib.retro_run()
        if self._frame is None:
            width, height = self.base_size
            self._frame = (width, height, bytes(width * height * 3))
        width, height, rgb = self._frame
        return Frame(width, height, rgb, bytes(self._audio), int(self.sample_rate), 2)

    def set_input(self, state: dict) -> None:
        self._pressed = {name for name, down in state.items() if down}

    def save_state(self) -> bytes:
        size = self._lib.retro_serialize_size()
        buf = (C.c_char * size)()
        if not self._lib.retro_serialize(C.cast(buf, C.c_void_p), size):
            raise RuntimeError("Ce cœur ne sait pas sauvegarder d'état")
        return bytes(buf)

    def load_state(self, data: bytes) -> None:
        buf = (C.c_char * len(data)).from_buffer_copy(data)
        if not self._lib.retro_unserialize(C.cast(buf, C.c_void_p), len(data)):
            raise RuntimeError("Ce cœur a refusé l'état")

    def close(self) -> None:
        if self._lib is not None and self._loaded:
            self._lib.retro_unload_game()
            self._lib.retro_deinit()
        self._loaded = False
