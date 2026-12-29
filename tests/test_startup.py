"""Check the command a developer runs from the repository root."""

import subprocess
import sys
import unittest
from pathlib import Path


class StartupTest(unittest.TestCase):
    def test_module_starts(self) -> None:
        result = subprocess.run(
            [sys.executable, "-m", "documind"],
            cwd=Path(__file__).resolve().parents[1],
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "DocuMind AI | Startup check passed.")
        self.assertEqual(result.stderr, "")
