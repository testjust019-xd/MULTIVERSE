import tempfile
import unittest
from pathlib import Path

from app.library import list_games, resolve_game


class LibraryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "snes").mkdir()
        (self.root / "Zelda.gba").write_bytes(b"x")
        (self.root / "mario.nes").write_bytes(b"x")
        (self.root / "snes" / "Metroid.SFC").write_bytes(b"x")
        (self.root / "notes.txt").write_text("pas un jeu")

    def tearDown(self):
        self.tmp.cleanup()

    def test_liste_les_jeux_tries_sans_les_autres_fichiers(self):
        games = list_games(self.root)
        self.assertEqual(
            [(g["name"], g["console"]) for g in games],
            [("mario", "NES"), ("Metroid", "SNES"), ("Zelda", "GBA")],
        )

    def test_id_est_le_chemin_relatif(self):
        ids = {g["id"] for g in list_games(self.root)}
        self.assertIn("snes/Metroid.SFC", ids)

    def test_dossier_absent_donne_liste_vide(self):
        self.assertEqual(list_games(self.root / "nope"), [])

    def test_resolve_game_valide(self):
        self.assertEqual(resolve_game(self.root, "mario.nes"), (self.root / "mario.nes").resolve())

    def test_resolve_game_refuse_la_sortie_du_dossier(self):
        self.assertIsNone(resolve_game(self.root, "../etc/passwd"))

    def test_resolve_game_refuse_un_fichier_qui_n_est_pas_un_jeu(self):
        self.assertIsNone(resolve_game(self.root, "notes.txt"))


if __name__ == "__main__":
    unittest.main()
