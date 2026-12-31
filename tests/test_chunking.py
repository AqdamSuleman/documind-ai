"""Chunk boundaries, page mapping and validation without a database."""

import unittest
from contextlib import closing
from pathlib import Path

from fastapi.testclient import TestClient
from pydantic import ValidationError

from documind.api import app
from documind.chunking import ChunkRequest, clean_page, split_pages


class ChunkingTest(unittest.TestCase):
    def test_cleaning_preserves_code_indentation(self) -> None:
        raw = "\r\nif True:  \r\n    print('ok')\x00\t\r"
        self.assertEqual(clean_page(raw), "if True:\n    print('ok')")

    def test_fixed_overlap_and_skipped_page(self) -> None:
        request = ChunkRequest(
            pages=["abcdeégh", "   ", "next"], strategy="fixed", chunk_size=5, overlap=2
        )
        chunks = split_pages(request)
        self.assertEqual([c.text for c in chunks], ["abcde", "deégh", "next"])
        self.assertEqual([c.page_number for c in chunks], [1, 1, 3])
        self.assertEqual([c.chunk_index for c in chunks], [0, 1, 2])
        for c in chunks:
            page = clean_page(request.pages[c.page_number - 1])
            self.assertEqual(c.text, page[c.start_char : c.end_char])

    def test_headings_ignore_fenced_code(self) -> None:
        page = "Intro\n# Setup\n~~~sh\n# a comment\n~~~\n## Run\nStart."
        chunks = split_pages(ChunkRequest(pages=[page], overlap=12))
        self.assertEqual([c.heading for c in chunks], [None, "Setup", "Run"])
        self.assertEqual("".join(c.text for c in chunks), page)

    def test_long_section_keeps_heading_and_covers_text(self) -> None:
        page = "# Guide\n" + "alpha beta gamma " * 12 + "end"
        chunks = split_pages(ChunkRequest(pages=[page], chunk_size=26, overlap=5))
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(c.heading == "Guide" and len(c.text) <= 26 for c in chunks))
        rebuilt = chunks[0].text + "".join(c.text[5:] for c in chunks[1:])
        self.assertEqual(rebuilt, page)

    def test_fixed_and_heading_previews(self) -> None:
        path = Path(__file__).resolve().parents[1] / "examples/pages.json"
        request = ChunkRequest.model_validate_json(path.read_text(encoding="utf-8"))
        with closing(TestClient(app)) as client:
            for strategy, count in [("fixed", 2), ("heading", 4)]:
                body = request.model_dump() | {"strategy": strategy}
                response = client.post("/api/v1/chunks/preview", json=body)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(len(response.json()), count)

    def test_invalid_windows_and_empty_text(self) -> None:
        for body in [
            {"pages": ["\x00", "  "]},
            {"pages": []},
            {"pages": ["a" * 100_001]},
            {"pages": ["example"], "chunk_size": 0},
            {"pages": ["example"], "chunk_size": 8, "overlap": 8},
        ]:
            with self.assertRaises(ValidationError):
                ChunkRequest(**body)

    def test_too_many_chunks_is_a_client_error(self) -> None:
        body = {"pages": ["a" * 1001], "chunk_size": 1}
        with closing(TestClient(app)) as client:
            response = client.post("/api/v1/chunks/preview", json=body)
        self.assertEqual(response.status_code, 422)
