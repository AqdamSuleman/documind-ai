"""Settings sources, validation and error reporting."""

import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from documind.config import load_settings
from documind.database import create_db_engine
from documind.exceptions import ConfigurationError


@patch.dict(os.environ, clear=True)
class SettingsTest(unittest.TestCase):
    def test_defaults_without_file(self) -> None:
        settings = load_settings(env_file=None)
        self.assertEqual(settings.environment, "development")
        self.assertEqual(settings.log_level, "INFO")

    def test_database_password_is_preserved_but_hidden(self) -> None:
        os.environ["DOCUMIND_DB_PASSWORD"] = "example%:a@b/c#"
        settings = load_settings(None)
        engine = create_db_engine(settings)
        self.addCleanup(engine.dispose)
        self.assertEqual(engine.url.password, os.environ["DOCUMIND_DB_PASSWORD"])
        self.assertNotIn("example", repr(settings))
        self.assertNotIn("example", repr(engine))

    def test_invalid_database_port(self) -> None:
        os.environ["DOCUMIND_DB_PORT"] = "65536"
        with self.assertRaisesRegex(ConfigurationError, "DOCUMIND_DB_PORT"):
            load_settings(None)

    def test_example_file_loads(self) -> None:
        example = Path(__file__).resolve().parents[1] / ".env.example"
        self.assertTrue(example.is_file())
        self.assertEqual(load_settings(example), load_settings(None))

    def test_environment_overrides_file_and_reloads(self) -> None:
        with TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            path.write_text(
                "DOCUMIND_ENVIRONMENT=production\nDOCUMIND_LOG_LEVEL=ERROR\n",
                encoding="utf-8",
            )
            self.assertEqual(load_settings(path).log_level, "ERROR")
            os.environ["DOCUMIND_LOG_LEVEL"] = "DEBUG"
            settings = load_settings(path)
            self.assertEqual(settings.environment, "production")
            self.assertEqual(settings.log_level, "DEBUG")

    def test_invalid_settings_report_both_fields_without_values(self) -> None:
        os.environ["DOCUMIND_ENVIRONMENT"] = "private-example"
        os.environ["DOCUMIND_LOG_LEVEL"] = "private-level"
        with self.assertRaises(ConfigurationError) as caught:
            load_settings(None)
        message = str(caught.exception)
        self.assertIn("DOCUMIND_ENVIRONMENT", message)
        self.assertIn("development", message)
        self.assertIn("DOCUMIND_LOG_LEVEL", message)
        self.assertIn("DEBUG", message)
        self.assertNotIn("private", message)

    def test_invalid_file_encoding(self) -> None:
        with TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            path.write_bytes(b"DOCUMIND_ENVIRONMENT=\xff")
            with self.assertRaisesRegex(ConfigurationError, "UTF-8"):
                load_settings(path)
