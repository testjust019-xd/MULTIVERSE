"""Teste la session de jeu de bout en bout, sans serveur web ni navigateur, avec le faux cœur C."""
import asyncio
import io
import json
import shutil
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from app.engines.libretro import LibretroEngine
from app.session import MSG_AUDIO, MSG_VIDEO, GameSession

HERE = Path(__file__).parent
CC = shutil.which("gcc") or shutil.which("cc") or shutil.which("clang")


async def wait_for(condition, timeout=3.0):
    end = asyncio.get_running_loop().time() + timeout
    while not condition():
        if asyncio.get_running_loop().time() > end:
            raise AssertionError("délai dépassé")
        await asyncio.sleep(0.01)


def videos(sent):
    return [m for m in sent if m[0] == MSG_VIDEO]


def pixel(video_message):
    return Image.open(io.BytesIO(video_message[6:])).convert("RGB").getpixel((8, 8))


@unittest.skipUnless(CC, "aucun compilateur C")
class SessionTest(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.core = Path(cls.tmp.name) / "fake_libretro.so"
        subprocess.run([CC, "-shared", "-fPIC", "-o", str(cls.core), str(HERE / "fake_core.c")], check=True)
        cls.rom = Path(cls.tmp.name) / "jeu.fake"
        cls.rom.write_bytes(bytes([5]) + b"abc")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def make_engine(self):
        engine = LibretroEngine(self.core)
        engine.load(self.rom)
        return engine

    async def play(self, script, factory=None):
        sent, texts = [], []
        inbox = asyncio.Queue()
        state_path = Path(self.tmp.name) / f"etat-{id(script)}.state"

        async def send_bytes(data):
            sent.append(data)

        async def send_text(text):
            texts.append(json.loads(text))

        async def receive():
            return await inbox.get()

        session = GameSession(factory or self.make_engine, state_path)
        task = asyncio.ensure_future(session.run(send_bytes, send_text, receive))
        await script(inbox, sent, texts, state_path)
        await inbox.put(None)  # le navigateur se déconnecte
        await asyncio.wait_for(task, 5)
        return sent, texts

    async def test_envoie_images_et_son_au_bon_format(self):
        async def script(inbox, sent, texts, state_path):
            await wait_for(lambda: len(videos(sent)) >= 5 and any(m[0] == MSG_AUDIO for m in sent))

        sent, texts = await self.play(script)
        self.assertEqual(texts[0]["event"], "started")
        self.assertEqual(texts[0]["fps"], 60.0)
        seqs = [struct.unpack(">I", m[1:5])[0] for m in videos(sent)]
        self.assertEqual(seqs, list(range(len(seqs))))
        b = pixel(videos(sent)[0])[2]
        self.assertGreater(b, 200)  # image bleue au repos
        audio = next(m for m in sent if m[0] == MSG_AUDIO)
        rate, channels = struct.unpack(">IB", audio[1:6])
        self.assertEqual((rate, channels, len(audio) - 6), (44100, 2, 735 * 4))

    async def test_touche_appuyee_puis_relachee(self):
        async def script(inbox, sent, texts, state_path):
            await wait_for(lambda: len(videos(sent)) >= 2)
            await inbox.put("b:a:1")
            await wait_for(lambda: videos(sent)[-1][5] == 1 and pixel(videos(sent)[-1])[0] > 200)
            await inbox.put("b:a:0")
            await wait_for(lambda: videos(sent)[-1][5] == 0 and pixel(videos(sent)[-1])[2] > 200)

        await self.play(script)

    async def test_touche_inconnue_est_ignoree(self):
        async def script(inbox, sent, texts, state_path):
            await wait_for(lambda: len(videos(sent)) >= 2)
            await inbox.put("b:turbo:1")
            await inbox.put("n'importe quoi")
            await asyncio.sleep(0.2)
            self.assertEqual(videos(sent)[-1][5], 0)

        sent, texts = await self.play(script)
        self.assertEqual([t["event"] for t in texts], ["started"])

    async def test_sauvegarde_puis_chargement_d_etat(self):
        async def script(inbox, sent, texts, state_path):
            await wait_for(lambda: len(videos(sent)) >= 3)
            await inbox.put("save")
            await wait_for(lambda: any(t["event"] == "saved" for t in texts))
            self.assertEqual(state_path.stat().st_size, 4)
            await inbox.put("load")
            await wait_for(lambda: any(t["event"] == "loaded" for t in texts))

        await self.play(script)

    async def test_chargement_sans_sauvegarde_donne_une_erreur(self):
        async def script(inbox, sent, texts, state_path):
            await inbox.put("load")
            await wait_for(lambda: any(t["event"] == "error" for t in texts))

        sent, texts = await self.play(script)
        self.assertIn("Aucune sauvegarde", next(t for t in texts if t["event"] == "error")["message"])

    async def test_moteur_qui_ne_demarre_pas_est_signale(self):
        def broken():
            raise RuntimeError("cœur introuvable")

        async def script(inbox, sent, texts, state_path):
            await wait_for(lambda: any(t["event"] == "error" for t in texts))

        sent, texts = await self.play(script, factory=broken)
        self.assertIn("cœur introuvable", texts[0]["message"])
        self.assertEqual(sent, [])


if __name__ == "__main__":
    unittest.main()
