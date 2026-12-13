import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.hardware import get_hardware_info
from app.rpcs3 import build_launch_command, find_rpcs3, resolve_ps3_boot_target


class HardwareInfoTest(unittest.TestCase):
    def test_report_has_expected_fields(self):
        report = get_hardware_info()
        self.assertIn("platform", report)
        self.assertIn("logical_cores", report)
        self.assertGreaterEqual(report["logical_cores"], 1)
        self.assertIsInstance(report["gpus"], list)


class Rpcs3Test(unittest.TestCase):
    def test_explicit_executable_is_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "rpcs3"
            exe.write_text("#!/bin/sh\\nexit 0\\n")
            exe.chmod(0o755)
            self.assertEqual(find_rpcs3(exe), exe.resolve())

    def test_missing_executable_returns_none(self):
        with patch.dict(os.environ, {"MV_RPCS3": "/path/that/does/not/exist"}):
            with patch("app.rpcs3.shutil.which", return_value=None):
                self.assertIsNone(find_rpcs3())

    def test_detects_ps3_game_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Game"
            eboot = root / "PS3_GAME" / "USRDIR" / "EBOOT.BIN"
            eboot.parent.mkdir(parents=True)
            eboot.write_bytes(b"test")
            self.assertEqual(resolve_ps3_boot_target(root), eboot.resolve())

    def test_rejects_directory_without_eboot(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                resolve_ps3_boot_target(tmp)

    def test_builds_argument_list_without_shell(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "rpcs3"
            exe.write_text("#!/bin/sh\\nexit 0\\n")
            exe.chmod(0o755)
            eboot = Path(tmp) / "EBOOT.BIN"
            eboot.write_bytes(b"test")
            self.assertEqual(build_launch_command(exe, eboot), [str(exe.resolve()), str(eboot.resolve())])


if __name__ == "__main__":
    unittest.main()
