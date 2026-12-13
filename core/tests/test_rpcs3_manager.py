import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from app.rpcs3_manager import Rpcs3Manager


class Rpcs3ManagerTest(unittest.TestCase):
    def make_inputs(self, root):
        executable = Path(root) / "rpcs3"
        executable.write_text("#!/bin/sh\nexit 0\n")
        executable.chmod(0o755)
        game = Path(root) / "Game" / "PS3_GAME" / "USRDIR" / "EBOOT.BIN"
        game.parent.mkdir(parents=True)
        game.write_bytes(b"test")
        return executable, game

    def test_status_starts_idle(self):
        manager = Rpcs3Manager()
        self.assertEqual(
            manager.status(),
            {"running": False, "pid": None, "game": None, "return_code": None},
        )

    @patch("app.rpcs3_manager.subprocess.Popen")
    def test_start_uses_safe_process_arguments(self, popen):
        process = Mock()
        process.pid = 4321
        process.poll.return_value = None
        popen.return_value = process
        with tempfile.TemporaryDirectory() as tmp:
            executable, game = self.make_inputs(tmp)
            manager = Rpcs3Manager()
            result = manager.start(game.parent.parent.parent.parent, executable)
            self.assertTrue(result["running"])
            self.assertEqual(result["pid"], 4321)
            args, kwargs = popen.call_args
            self.assertEqual(args[0], [str(executable.resolve()), str(game.resolve())])
            self.assertIs(kwargs["shell"], False)
            self.assertEqual(kwargs["stdin"], __import__("subprocess").DEVNULL)

    @patch("app.rpcs3_manager.subprocess.Popen")
    def test_duplicate_start_is_rejected(self, popen):
        process = Mock()
        process.pid = 4321
        process.poll.return_value = None
        popen.return_value = process
        with tempfile.TemporaryDirectory() as tmp:
            executable, game = self.make_inputs(tmp)
            manager = Rpcs3Manager()
            game_root = game.parents[3]
            manager.start(game_root, executable)
            with self.assertRaises(RuntimeError):
                manager.start(game_root, executable)
            self.assertEqual(popen.call_count, 1)

    @patch("app.rpcs3_manager.subprocess.Popen")
    def test_stop_terminates_running_process(self, popen):
        process = Mock()
        process.pid = 4321
        process.poll.side_effect = [None, None]
        process.returncode = 0
        popen.return_value = process
        with tempfile.TemporaryDirectory() as tmp:
            executable, game = self.make_inputs(tmp)
            manager = Rpcs3Manager()
            manager.start(game.parents[3], executable)
            result = manager.stop()
            process.terminate.assert_called_once()
            process.wait.assert_called_once_with(timeout=5)
            self.assertFalse(result["running"])


if __name__ == "__main__":
    unittest.main()
