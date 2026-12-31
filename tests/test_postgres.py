"""Opt in with DOCUMIND_TEST_POSTGRES=1 after running the migrations."""

import os
import unittest
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from documind.api import app
from documind.database import ChunkRow, DocumentRow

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
            with (
                self.subTest(filename=filename, size=size),
                Session(app.state.engine) as session,
            ):
                row = DocumentRow(id=uuid4(), filename=filename, size_bytes=size)
                session.add(row)
                with self.assertRaises(IntegrityError):
                    session.flush()

    def test_chunk_replacement_order_isolation_and_cascade(self) -> None:
        def create_record(filename: str) -> str:
            response = self.client.post(
                DOCUMENTS, json={"filename": filename, "size_bytes": 10}
            )
            self.assertEqual(response.status_code, 201)
            url = f"{DOCUMENTS}/{response.json()['id']}"
            self.addCleanup(self.client.delete, url)
            return url

        first = create_record("one.md")
        second = create_record("two.md")
        url = first + "/chunks"
        body = {"pages": ["# One\nFirst", "", "# Two\nSecond"]}
        saved = self.client.put(url, json=body)
        self.assertEqual(saved.status_code, 200)
        self.assertEqual([c["page_number"] for c in saved.json()], [1, 3])
        self.assertEqual(self.client.get(url).json(), saved.json())
        self.assertEqual(self.client.get(second + "/chunks").json(), [])
        self.assertEqual(self.client.put(url, json={"pages": [" "]}).status_code, 422)
        self.assertEqual(self.client.get(url).json(), saved.json())
        replaced = self.client.put(url, json={"pages": ["replacement"]})
        self.assertEqual(len(replaced.json()), 1)
        self.assertEqual(self.client.get(url).json()[0]["text"], "replacement")
        self.assertEqual(self.client.delete(first).status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 404)
        with Session(app.state.engine) as session:
            self.assertIsNone(session.get(ChunkRow, UUID(replaced.json()[0]["id"])))
