"""Check document metadata without opening or storing any documents."""

import unittest
from uuid import UUID

from pydantic import ValidationError

from documind.models import Document, DocumentMetadata


class DocumentTest(unittest.TestCase):
    def test_metadata_trims_names_and_allows_zero_bytes(self) -> None:
        metadata = DocumentMetadata(filename="  manual.md  ", size_bytes=0)
        self.assertEqual(metadata.filename, "manual.md")
        self.assertEqual(metadata.size_bytes, 0)

    def test_filename_must_be_a_plain_name(self) -> None:
        names = (
            "", "  ", ".", "..", "../a", r"dir\a", "a\0b", "a\nb", "a\n", "a" * 256,
        )
        for name in names:
            with (
                self.subTest(name=name),
                self.assertRaisesRegex(ValidationError, "filename"),
            ):
                DocumentMetadata(filename=name, size_bytes=1)

    def test_size_requires_a_nonnegative_integer(self) -> None:
        for size in (-1, 1.5, True, "12", None):
            with (
                self.subTest(size=size),
                self.assertRaisesRegex(ValidationError, "size_bytes"),
            ):
                DocumentMetadata(filename="guide.txt", size_bytes=size)

    def test_unexpected_fields_are_rejected_without_echoing_content(self) -> None:
        with self.assertRaises(ValidationError) as caught:
            DocumentMetadata(filename="note.md", size_bytes=5, text="private example")
        self.assertIn("text", str(caught.exception))
        self.assertNotIn("private example", str(caught.exception))

    def test_document_ids_are_distinct_and_round_trip(self) -> None:
        first = Document(filename="guide.md", size_bytes=10)
        second = Document(filename="guide.md", size_bytes=10)
        self.assertIsInstance(first.id, UUID)
        self.assertNotEqual(first.id, second.id)
        self.assertEqual(Document.model_validate_json(first.model_dump_json()), first)
