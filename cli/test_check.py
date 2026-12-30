"""A badly formatted file fails `check.sh`, here in a project that copied no tests or hooks."""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


class CheckScriptTest(unittest.TestCase):
    def test_bad_format_fails_until_fixed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "cli").mkdir()
            shutil.copy(Path(__file__).with_name("check.sh"), Path(tmp) / "cli")
            (Path(tmp) / ".prettierrc").write_text("{}\n")
            note = Path(tmp) / "NOTE.md"
            for text, code in (("*Utility*\n", 1), ("_Utility_\n", 0)):
                note.write_text(text)
                run = subprocess.run(["bash", "cli/check.sh"], cwd=tmp, capture_output=True, text=True)
                self.assertEqual(run.returncode, code, run.stderr)
