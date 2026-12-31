"""HTTP contract tests. TestClient runs the app without binding a network port."""

import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from documind.api import app
from documind.config import Settings
from documind.exceptions import ConfigurationError

HEALTH = "/api/v1/health"
VALIDATE = "/api/v1/documents/validate"


class ApiTest(unittest.TestCase):
    def setUp(self) -> None:
        # Keep local .env files and shell variables out of the HTTP tests.
        settings = Settings(environment="test", log_level="WARNING", db_password=None)
        self.enterContext(patch("documind.api.load_settings", return_value=settings))
        self.client = self.enterContext(TestClient(app))

    def test_health_returns_ok(self) -> None:
        response = self.client.get(HEALTH)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_storage_requires_database_configuration(self) -> None:
        response = self.client.post(
            "/api/v1/documents", json={"filename": "guide.md", "size_bytes": 2}
        )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json()["detail"], "Document storage is not configured."
        )

    def test_validation_returns_only_normalized_metadata(self) -> None:
        data = {"filename": " docker-guide.md ", "size_bytes": 2048}
        response = self.client.post(VALIDATE, json=data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(), {"filename": "docker-guide.md", "size_bytes": 2048}
        )

    def test_rejects_missing_or_invalid_fields(self) -> None:
        cases = [
            ({"filename": "manual.md"}, "size_bytes"),
            ({"size_bytes": 10}, "filename"),
            ({"filename": "   ", "size_bytes": 0}, "filename"),
            ({"filename": "guide.md", "size_bytes": -1}, "size_bytes"),
            ({"filename": "guide.md", "size_bytes": 2**63}, "size_bytes"),
            ({"filename": "guide.md", "size_bytes": "10"}, "size_bytes"),
        ]
        for body, field in cases:
            with self.subTest(body=body):
                response = self.client.post(VALIDATE, json=body)
                self.assertEqual(response.status_code, 422)
                error = response.json()["detail"][0]
                self.assertEqual(error["loc"], ["body", field])
                self.assertTrue(error["msg"])

    def test_errors_do_not_echo_private_values_or_unknown_keys(self) -> None:
        data = {"filename": "../private.txt", "size_bytes": 42, "private-key": "secret"}
        response = self.client.post(VALIDATE, json=data)
        self.assertEqual(response.status_code, 422)
        self.assertNotIn("private", response.text)
        self.assertNotIn("secret", response.text)
        for error in response.json()["detail"]:
            self.assertEqual(set(error), {"loc", "msg", "type"})

    def test_malformed_json_is_rejected(self) -> None:
        response = self.client.post(
            VALIDATE,
            content='{"filename": "private.txt",',
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"][0]["type"], "json_invalid")
        self.assertNotIn("private", response.text)

    def test_wrong_method_and_unknown_version(self) -> None:
        self.assertEqual(self.client.get(VALIDATE).status_code, 405)
        self.assertEqual(self.client.get("/api/v2/health").status_code, 404)

    def test_swagger_and_openapi(self) -> None:
        docs = self.client.get("/")
        self.assertEqual(docs.status_code, 200)
        self.assertEqual(docs.url.path, "/docs")
        self.assertIn("SwaggerUIBundle", docs.text)
        self.assertIn("/openapi.json", docs.text)
        schema = self.client.get("/openapi.json").json()
        self.assertIn("get", schema["paths"][HEALTH])
        post = schema["paths"][VALIDATE]["post"]
        self.assertTrue(post["requestBody"]["required"])
        self.assertIn("422", post["responses"])


class ApiStartupTest(unittest.TestCase):
    def test_invalid_configuration_stops_startup(self) -> None:
        with (
            patch("documind.api.load_settings", side_effect=ConfigurationError),
            self.assertRaises(ConfigurationError),
            TestClient(app),
        ):
            self.fail("The server accepted invalid settings")
