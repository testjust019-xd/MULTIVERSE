"""Teste le moteur libretro avec un faux cœur compilé en C. Ignoré si aucun compilateur C n'est disponible."""
import shutil
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

from app.engines.libretro import LibretroEngine, PIXEL_0RGB1555, PIXEL_XRGB8888, convert_to_rgb

HERE = Path(__file__).parent
CC = shutil.which("gcc") or shutil.which("cc") or shutil.which("clang")


@unittest.skipUnless(CC, "aucun compilateur C")
class LibretroEngineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.core = Path(cls.tmp.name) / "fake_libretro.so"
        subprocess.run([CC, "-shared", "-fPIC", "-o", str(cls.core), str(HERE / "fake_core.c")], check=True)
        cls.rom = Path(cls.tmp.name) / "jeu.fake"
        cls.rom.write_bytes(bytes([5]) + b"reste du jeu")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.engine = LibretroEngine(self.core)
        self.engine.load(self.rom)

    def tearDown(self):
        self.engine.close()

    def test_lit_les_infos_du_coeur(self):
        self.assertEqual(self.engine.fps, 60.0)
        self.assertEqual(self.engine.sample_rate, 44100.0)
        self.assertEqual(self.engine.base_size, (16, 16))

    def test_image_au_repos_est_bleue_et_sans_bourrage(self):
        frame = self.engine.run_frame()
        self.assertEqual((frame.width, frame.height), (16, 16))
        self.assertEqual(len(frame.rgb), 16 * 16 * 3)
        self.assertEqual(set(frame.rgb[i:i + 3] for i in range(0, len(frame.rgb), 3)), {bytes([0, 0, 255])})

    def test_touche_a_rend_l_image_rouge(self):
        self.engine.set_input({"a": True})
        frame = self.engine.run_frame()
        self.assertEqual(frame.rgb[:3], bytes([255, 0, 0]))
        self.engine.set_input({"a": False})
        self.assertEqual(self.engine.run_frame().rgb[:3], bytes([0, 0, 255]))

    def test_son_stereo_de_735_images(self):
        frame = self.engine.run_frame()
        self.assertEqual(frame.channels, 2)
        self.assertEqual(frame.sample_rate, 44100)
        self.assertEqual(len(frame.audio), 735 * 2 * 2)
        # Le compteur démarre à 5 (premier octet du jeu) et passe à 6 au premier appel.
        self.assertEqual(struct.unpack("<h", frame.audio[:2])[0], 6)

    def test_sauvegarde_et_chargement_d_etat(self):
        for _ in range(3):
            self.engine.run_frame()
        state = self.engine.save_state()
        self.assertEqual(struct.unpack("<I", state)[0], 8)  # 5 + 3 images
        for _ in range(4):
            self.engine.run_frame()
        self.engine.load_state(state)
        frame = self.engine.run_frame()
        self.assertEqual(struct.unpack("<h", frame.audio[:2])[0], 9)

    def test_jeu_inexistant_leve_une_erreur(self):
        engine = LibretroEngine(self.core)
        with self.assertRaises(FileNotFoundError):
            engine.load(Path(self.tmp.name) / "absent.fake")


class ConversionTest(unittest.TestCase):
    def test_xrgb8888_avec_bourrage(self):
        # 2 pixels utiles + 1 de bourrage par ligne ; octets en mémoire : B, G, R, X
        line = bytes([10, 20, 30, 0, 40, 50, 60, 0, 1, 1, 1, 1])
        rgb = convert_to_rgb(line * 2, 2, 2, 12, PIXEL_XRGB8888)
        self.assertEqual(rgb, bytes([30, 20, 10, 60, 50, 40] * 2))

    def test_0rgb1555(self):
        pixel = (31 << 10) | (0 << 5) | 31  # rouge et bleu au maximum
        rgb = convert_to_rgb(struct.pack("<H", pixel), 1, 1, 2, PIXEL_0RGB1555)
        self.assertEqual(rgb, bytes([255, 0, 255]))


if __name__ == "__main__":
    unittest.main()
