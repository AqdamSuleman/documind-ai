"""Opt in with DOCUMIND_TEST_POSTGRES=1 after running the migrations."""

import os
import unittest
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from documind.api import app
from documind.database import DocumentRow

DOCUMENTS = "/api/v1/documents"


@unittest.skipUnless(
    os.environ.get("DOCUMIND_TEST_POSTGRES") == "1",
    "Set DOCUMIND_TEST_POSTGRES=1 to exercise the local PostgreSQL database",
)
class PostgresTest(unittest.TestCase):
    def setUp(self) -> None:
        self.client = self.enterContext(TestClient(app))
        self.assertIsNotNone(app.state.engine, "Configure the local database first")

    def test_create_read_update_and_delete_across_requests(self) -> None:
        body = {"filename": " example.md ", "size_bytes": 2048}
        created = self.client.post(DOCUMENTS, json=body)
        self.assertEqual(created.status_code, 201)
        document_id = str(UUID(created.json()["id"]))
        url = f"{DOCUMENTS}/{document_id}"
        # Only remove the record created by this test, even if an assertion fails.
        self.addCleanup(self.client.delete, url)
        expected = {"id": document_id, "filename": "example.md", "size_bytes": 2048}
        self.assertEqual(created.json(), expected)
        self.assertEqual(self.client.get(url).json(), expected)

        replacement = {"filename": "revised.md", "size_bytes": 2**32}
        updated = self.client.put(url, json=replacement)
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json(), {"id": document_id, **replacement})
        self.assertEqual(self.client.get(url).json(), updated.json())

        invalid = self.client.put(url, json={"filename": "../x", "size_bytes": -1})
        self.assertEqual(invalid.status_code, 422)
        self.assertEqual(self.client.get(url).json(), updated.json())

        deleted = self.client.delete(url)
        self.assertEqual(deleted.status_code, 204)
        self.assertEqual(deleted.content, b"")
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_missing_records_return_not_found(self) -> None:
        url = f"{DOCUMENTS}/{uuid4()}"
        body = {"filename": "missing.md", "size_bytes": 0}
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.put(url, json=body).status_code, 404)
        self.assertEqual(self.client.delete(url).status_code, 404)

    def test_table_enforces_constraints_even_without_api_validation(self) -> None:
        for filename, size in [("   ", 1), ("example.md", -1)]:
            with self.subTest(filename=filename, size=size):
                with Session(app.state.engine) as session:
                    row = DocumentRow(id=uuid4(), filename=filename, size_bytes=size)
                    session.add(row)
                    with self.assertRaises(IntegrityError):
                        session.flush()
