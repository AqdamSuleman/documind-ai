"""Read supported documents locally. Preserve the order of all source pages."""

import json
import subprocess
import sys
from pathlib import Path
from threading import BoundedSemaphore

from .chunking import MAX_CHARACTERS

FILE_TYPES = {
    ".pdf": "application/pdf",
    ".txt": "text/plain",
    ".md": "text/markdown",
    ".markdown": "text/markdown",
}
PDF_SLOTS = BoundedSemaphore(2)


class UnsupportedFile(ValueError):
    """The file type or declared content type is unsupported."""


def read_pdf(data: bytes) -> list[str]:
    """PyMuPDF requires separate processes for concurrent parsing."""
    if not data.startswith(b"%PDF-"):
        raise ValueError("Expected a valid PDF file.")
    try:
        with PDF_SLOTS:
            result = subprocess.run(
                [sys.executable, "-m", "documind.pdf_reader"],
                input=data,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                timeout=12,
                check=True,
            )
        output = json.loads(result.stdout)
    except (subprocess.SubprocessError, json.JSONDecodeError):
        raise ValueError("Cannot read this PDF. Try a smaller, valid file.") from None
    if "error" in output:
        raise ValueError(output["error"])
    return output["pages"]


def parse_file(
    filename: str, content_type: str | None, data: bytes
) -> tuple[str, list[str]]:
    """Validate the extension, declared type and actual bytes before saving."""
    media_type = FILE_TYPES.get(Path(filename).suffix.lower())
    if not media_type:
        raise UnsupportedFile("Choose a PDF, TXT or Markdown file.")
    declared = (content_type or "").partition(";")[0].strip().lower()
    allowed = {"", "application/octet-stream", media_type}
    if media_type == "text/markdown":
        allowed.update({"text/plain", "text/x-markdown"})
    if declared not in allowed:
        raise UnsupportedFile("The content type does not match the file extension.")

    if media_type == "application/pdf":
        pages = read_pdf(data)
    else:
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise ValueError("Text and Markdown files must use UTF-8.") from None
        if len(text) > MAX_CHARACTERS:
            raise ValueError("Text exceeds 100,000 characters.")
        if text.startswith("%PDF-") or any(
            ord(char) < 32 and char not in "\r\n\t\f" for char in text
        ):
            raise ValueError("Expected plain text or Markdown.")
        pages = [text]

    if not any(page.strip() for page in pages):
        raise ValueError("No readable text found. Scans need OCR before upload.")
    return media_type, pages
