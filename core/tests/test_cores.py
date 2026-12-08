import tempfile
import unittest
from pathlib import Path

from app.cores import find_core
from app.library import console_of, state_filename


class CoresTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.a = Path(self.tmp.name) / "a"
        self.b = Path(self.tmp.name) / "b"
        self.a.mkdir()
        self.b.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_trouve_le_coeur_prefere(self):
        (self.a / "nestopia_libretro.so").write_bytes(b"x")
        (self.a / "fceumm_libretro.so").write_bytes(b"x")
        self.assertEqual(find_core("NES", [self.a]).name, "fceumm_libretro.so")

    def test_se_rabat_sur_un_autre_coeur(self):
        (self.a / "nestopia_libretro.so").write_bytes(b"x")
        self.assertEqual(find_core("NES", [self.a]).name, "nestopia_libretro.so")

    def test_cherche_dans_plusieurs_dossiers_dans_l_ordre(self):
        (self.b / "snes9x_libretro.so").write_bytes(b"x")
        self.assertEqual(find_core("SNES", [self.a, self.b]), self.b / "snes9x_libretro.so")

    def test_aucun_coeur_ou_console_inconnue(self):
        self.assertIsNone(find_core("NES", [self.a]))
        self.assertIsNone(find_core("PlayStation", [self.a, self.b]))

    def test_dossier_absent_ne_plante_pas(self):
        self.assertIsNone(find_core("NES", [Path(self.tmp.name) / "absent"]))


class LibraryHelpersTest(unittest.TestCase):
    def test_console_of(self):
        self.assertEqual(console_of("Zelda.GBA"), "GBA")
        self.assertIsNone(console_of("notes.txt"))

    def test_state_filename_n_a_pas_de_dossier(self):
        self.assertEqual(state_filename("snes/Metroid.sfc"), "snes__Metroid.sfc.state")


if __name__ == "__main__":
    unittest.main()
