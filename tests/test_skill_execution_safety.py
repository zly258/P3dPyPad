"""Offline regression for explicit review and non-destructive CAD orchestration."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from tools.autocad_runner import unattended_runner as runner
from tools.autocad_runner.modal_watchdog import ModalWatchdog

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "plant3d-python-cad-generator" / "scripts"


class TestSkillExecutionSafety(unittest.TestCase):
    def test_skill_copies_match(self):
        for name in ("modal_watchdog.py", "unattended_runner.py"):
            self.assertEqual((SKILL / name).read_bytes(), (ROOT / "tools/autocad_runner" / name).read_bytes())

    def test_existing_cad_never_attached_or_killed(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            source = folder / "source"; source.mkdir()
            with patch.object(runner, "os") as mock_os, \
                 patch.object(runner, "find_autocad_plant3d_exe", return_value="acad.exe"), \
                 patch.object(runner, "_running_cad", return_value=["123"]), patch.object(runner.subprocess, "Popen") as popen:
                mock_os.name = "nt"
                mock_os.environ = {}
                with self.assertRaisesRegex(RuntimeError, "already running"):
                    runner.run_unattended_test(str(source), str(folder / "out"), reviewed_scripts=True)
                popen.assert_not_called()
        # Explicit review gate precedes platform and host access.
        with patch.object(runner.subprocess, "Popen") as popen:
            with self.assertRaisesRegex(ValueError, "approval required"):
                runner.run_unattended_test(scripts_dir=".")
            popen.assert_not_called()

    def test_generated_script_does_not_override_security_or_save(self):
        with TemporaryDirectory() as temp:
            script = Path(temp) / "batch.scr"
            runner._write_batch_script(script, close_after=True)
            self.assertEqual(script.read_text().splitlines(), ["PYBATCH_RUN", "_.QUIT"])

    def test_external_plugin_must_match_reviewed_hash(self):
        with TemporaryDirectory() as temp:
            dll = Path(temp) / "reviewed.dll"
            dll.write_bytes(b"fixture")
            with self.assertRaises(ValueError):
                runner._checked_plugin(dll, None)
            self.assertEqual(runner._checked_plugin(dll, hashlib.sha256(b"fixture").hexdigest()), dll)

    def test_unreviewed_script_never_executed(self):
        with TemporaryDirectory() as temp:
            source = Path(temp) / "Example.py"
            marker = Path(temp) / "marker"
            source.write_text("from pathlib import Path\nPath(%r).touch()\n" % str(marker))
            for tool in ("deliver.py", "standalone_manifold_preview.py"):
                result = subprocess.run([sys.executable, str(SKILL / tool), str(source)], cwd=temp, capture_output=True)
                self.assertEqual(result.returncode, 2)
                self.assertFalse(marker.exists())

    def test_watchdog_empty_pid_set_never_scans(self):
        with patch("tools.autocad_runner.modal_watchdog.user32") as api:
            ModalWatchdog()._scan_and_handle_dialogs()
            api.EnumWindows.assert_not_called()


if __name__ == "__main__":
    unittest.main()
