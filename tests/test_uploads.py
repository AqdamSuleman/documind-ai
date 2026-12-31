"""Exercise real multipart requests and PDF extraction without PostgreSQL."""

import os
import subprocess
import unittest
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from unittest.mock import Mock, patch
from uuid import UUID, uuid4

import pymupdf
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from documind.api import app
from documind.database import ChunkRow, DocumentRow, SourceRow
from documind.documents import get_session
from documind.parsing import parse_file, read_pdf
from documind.uploads import MAX_FILE_BYTES

DOCUMENTS = "/api/v1/documents"
UPLOAD = DOCUMENTS + "/upload"


def make_pdf(*pages: str, encrypted: bool = False) -> bytes:
    with pymupdf.open() as document:
        for text in pages:
            page = document.new_page()
            if text:
                page.insert_text((50, 80), text)
        if encrypted:
            return document.tobytes(
                encryption=pymupdf.PDF_ENCRYPT_AES_256,
                owner_pw="owner-example",
                user_pw="reader-example",
            )
        return document.tobytes()


class ParsingTest(unittest.TestCase):
    def test_utf8_bom_markdown_and_indentation(self) -> None:
        text = "# Café\r\n    code"
        body = text.encode("utf-8-sig")
        for name in ["guide.MD", "guide.markdown"]:
            self.assertEqual(
                parse_file(name, "text/plain; charset=utf-8", body),
                ("text/markdown", [text]),
            )
        self.assertEqual(
            parse_file("notes.txt", "application/octet-stream", body),
            ("text/plain", [text]),
        )

    def test_pdf_keeps_blank_pages_in_order(self) -> None:
        data = make_pdf("Page one", "", "Page three")
        self.assertEqual(read_pdf(data), ["Page one", "", "Page three"])

    def test_pdf_timeout_is_reported_without_file_contents(self) -> None:
        timeout = subprocess.TimeoutExpired("example", 12, output=b"private")
        with (
            patch("documind.parsing.subprocess.run", side_effect=timeout),
            self.assertRaisesRegex(ValueError, "Cannot read") as error,
        ):
            read_pdf(b"%PDF-private")
        self.assertNotIn("private", str(error.exception))


class UploadValidationTest(unittest.TestCase):
    def setUp(self) -> None:
        self.session = Mock(spec=Session)
        self.enterContext(
            patch.dict(app.dependency_overrides, {get_session: lambda: self.session})
        )
        self.client = self.enterContext(TestClient(app))

    def tearDown(self) -> None:
        self.assertEqual(
            self.session.method_calls, [], "Invalid upload reached storage"
        )

    def test_bad_names_types_and_text(self) -> None:
        for name, data, mime, status in [
            ("../private.md", b"private", "text/plain", 422),
            ("private.zip", b"private", "application/zip", 415),
            ("private.txt", b"private", "application/pdf", 415),
            ("private.pdf", b"private", "application/pdf", 422),
            ("private.txt", b"%PDF-1.7\nprivate", "text/plain", 422),
            ("private.md", b"", "text/plain", 422),
            ("private.txt", b" \n\t", "text/plain", 422),
            ("private.md", b"\xffprivate", "text/markdown", 422),
            ("private.txt", b"\x00private", "text/plain", 422),
            ("private.txt", b"a" * 100_001, "text/plain", 422),
            ("private.md", b"# Section\n" * 1001, "text/markdown", 422),
        ]:
            with self.subTest(name=name, mime=mime, size=len(data)):
                response = self.client.post(UPLOAD, files={"file": (name, data, mime)})
                self.assertEqual(response.status_code, status)
                self.assertNotIn("private", response.text)

    def test_bad_pdf_encrypted_blank_and_excess_pages(self) -> None:
        for data, message in [
            (b"%PDF-1.7\nprivate", "Cannot read"),
            (make_pdf("private", encrypted=True), "encryption"),
            (make_pdf(""), "OCR"),
            (make_pdf(*([""] * 101)), "100 pages"),
        ]:
            with self.subTest(message=message):
                response = self.client.post(
                    UPLOAD, files={"file": ("private.pdf", data, "application/pdf")}
                )
                self.assertEqual(response.status_code, 422)
                self.assertIn(message, response.text)
                self.assertNotIn("private", response.text)

    def test_file_and_request_size_limits(self) -> None:
        for size in [MAX_FILE_BYTES + 1, MAX_FILE_BYTES + 32_768]:
            with self.subTest(size=size):
                response = self.client.post(
                    UPLOAD, files={"file": ("big.txt", b"x" * size, "text/plain")}
                )
                self.assertEqual(response.status_code, 413)

    def test_requires_exactly_one_file(self) -> None:
        self.assertEqual(self.client.post(UPLOAD).status_code, 422)
        part = ("file", ("test.txt", b"text", "text/plain"))
        response = self.client.post(UPLOAD, files=[part, part])
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client.get("/api/v1/health").status_code, 200)


@unittest.skipUnless(os.getenv("DOCUMIND_TEST_POSTGRES") == "1", "Needs PostgreSQL")
class StoredUploadTest(unittest.TestCase):
    def setUp(self) -> None:
        self.client = self.enterContext(TestClient(app))

    def upload(self, name: str, data: bytes, mime: str) -> dict:
        response = self.client.post(UPLOAD, files={"file": (name, data, mime)})
        self.assertEqual(response.status_code, 201)
        record = response.json()
        self.addCleanup(self.client.delete, f"{DOCUMENTS}/{record['id']}")
        return record

    def test_pdf_source_pages_passages_and_deletion(self) -> None:
        data = make_pdf("Docker status", "", "Back up PostgreSQL with pg_dump.")
        result = self.upload("guide.pdf", data, "application/pdf")
        document_id = UUID(result["id"])
        url = f"{DOCUMENTS}/{document_id}"
        self.assertEqual(result["size_bytes"], len(data))
        self.assertEqual(result["page_count"], 3)
        self.assertEqual(result["media_type"], "application/pdf")
        with Session(app.state.engine) as session:
            row = session.get(SourceRow, document_id)
            self.assertEqual(row.original, data)
            self.assertEqual(row.sha256, sha256(data).hexdigest())

        source = self.client.get(url + "/pages").json()
        self.assertEqual(source["filename"], "guide.pdf")
        self.assertEqual(source["id"], result["id"])
        self.assertEqual(
            source["pages"], ["Docker status", "", "Back up PostgreSQL with pg_dump."]
        )
        chunks = self.client.get(url + "/chunks").json()
        self.assertEqual([c["page_number"] for c in chunks], [1, 3])
        for chunk in chunks:
            self.assertEqual(chunk["document_id"], result["id"])
            self.assertEqual(chunk["text"], source["pages"][chunk["page_number"] - 1])

        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get(url + "/pages").status_code, 404)
        with Session(app.state.engine) as session:
            self.assertIsNone(session.get(SourceRow, document_id))
            self.assertIsNone(session.get(ChunkRow, UUID(chunks[0]["id"])))
        self.assertNotEqual(
            self.upload("copy.pdf", data, "application/pdf")["id"], result["id"]
        )

    def test_markdown_keeps_source_during_rechunking(self) -> None:
        text = f"# Setup\nFirst\n# Run\nSecond {uuid4()}"
        result = self.upload("notes.md", text.encode(), "text/markdown")
        url = f"{DOCUMENTS}/{result['id']}"
        original = self.client.get(url + "/chunks").json()
        self.assertEqual([c["heading"] for c in original], ["Setup", "Run"])
        edit = {"filename": "changed.txt", "size_bytes": 0}
        self.assertEqual(self.client.put(url, json=edit).status_code, 409)
        bad = self.client.put(url + "/chunks", json={"pages": ["unrelated"]})
        self.assertEqual(bad.status_code, 409)
        self.assertEqual(self.client.get(url + "/chunks").json(), original)
        body = {"pages": [text], "strategy": "fixed"}
        changed = self.client.put(url + "/chunks", json=body)
        self.assertEqual([c["text"] for c in changed.json()], [text])
        self.assertEqual(self.client.get(url + "/pages").json()["pages"], [text])

    def test_document_list_excludes_content_and_includes_metadata_only(self) -> None:
        name = f"{uuid4()}.txt"
        data = f"Café {uuid4()}".encode()
        result = self.upload(name, data, "text/plain")
        response = self.client.post(DOCUMENTS, json={"filename": name, "size_bytes": 0})
        metadata = response.json()
        url = f"{DOCUMENTS}/{metadata['id']}"
        self.addCleanup(self.client.delete, url)
        self.assertEqual(self.client.get(url + "/pages").status_code, 404)
        self.assertEqual(self.client.get(DOCUMENTS + "?limit=101").status_code, 422)
        self.assertEqual(self.client.get(DOCUMENTS + "?offset=-1").status_code, 422)

        records = []
        while True:
            page = self.client.get(
                DOCUMENTS, params={"limit": 100, "offset": len(records)}
            ).json()
            records.extend(page)
            if len(page) < 100:
                break
        self.assertIn(result, records)
        self.assertIn(metadata | {"media_type": None, "page_count": None}, records)
        self.assertEqual(
            set(result), {"id", "filename", "size_bytes", "media_type", "page_count"}
        )
        pages = self.client.get(f"{DOCUMENTS}/{result['id']}/pages").json()
        self.assertEqual(pages["pages"], [data.decode()])

    def test_concurrent_duplicates_leave_only_one_document(self) -> None:
        data = f"One upload {uuid4()}".encode()
        names = [f"{uuid4()}.txt", f"{uuid4()}.md"]

        def send(name):
            return self.client.post(UPLOAD, files={"file": (name, data, "text/plain")})

        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = list(pool.map(send, names))
        for response in responses:
            if response.status_code == 201:
                self.addCleanup(
                    self.client.delete, f"{DOCUMENTS}/{response.json()['id']}"
                )
        self.assertCountEqual([r.status_code for r in responses], [201, 409])
        with Session(app.state.engine) as session:
            query = select(DocumentRow.id).where(DocumentRow.filename.in_(names))
            self.assertEqual(len(session.scalars(query).all()), 1)

    @unittest.skipUnless(os.getenv("DOCUMIND_TEST_MODEL") == "1", "Needs MiniLM")
    def test_uploaded_pages_can_be_searched_by_meaning(self) -> None:
        data = make_pdf(
            "Create a Python environment with venv.",
            "",
            "Use pg_dump to export a PostgreSQL database.",
        )
        result = self.upload("topics.pdf", data, "application/pdf")
        source = self.client.get(f"{DOCUMENTS}/{result['id']}/pages").json()
        body = {
            "pages": source["pages"],
            "query": "How can I back up my database?",
            "top_k": 1,
        }
        response = self.client.post("/api/v1/search/preview", json=body)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["results"][0]["chunk"]["page_number"], 3)
