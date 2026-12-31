"""Exercise the real command without reading a developer's local .env."""

import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


def run_startup(**settings: str) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("DOCUMIND_")}
    env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1])
    env.update(settings)
    with TemporaryDirectory() as directory:
        return subprocess.run(
            [sys.executable, "-m", "documind"],
            cwd=directory,
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )


class StartupTest(unittest.TestCase):
    def test_module_starts(self) -> None:
        result = run_startup()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "DocuMind AI | Startup check passed.")
        self.assertEqual(result.stderr, "")

    def test_debug_log_goes_to_stderr(self) -> None:
        result = run_startup(DOCUMIND_ENVIRONMENT="test", DOCUMIND_LOG_LEVEL="DEBUG")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stderr.strip(), "DEBUG documind Loaded settings for test"
        )
        self.assertEqual(result.stdout.strip(), "DocuMind AI | Startup check passed.")

    def test_invalid_configuration_exits_cleanly(self) -> None:
        result = run_startup(DOCUMIND_LOG_LEVEL="sensitive-example")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("DOCUMIND_LOG_LEVEL", result.stderr)
        self.assertIn("INFO", result.stderr)
        self.assertNotIn("sensitive-example", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
