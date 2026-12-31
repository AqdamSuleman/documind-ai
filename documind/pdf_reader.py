"""Read one PDF in a short-lived process, separate from FastAPI's worker threads."""

import json
import sys

from .chunking import MAX_CHARACTERS, MAX_PAGES


class InvalidPDF(ValueError):
    """A validation message safe to show to the uploader."""


def extract(data: bytes) -> list[str]:
    import pymupdf

    pymupdf.set_messages(stream=sys.stderr)
    with pymupdf.open(stream=data, filetype="pdf") as document:
        if not document.is_pdf or document.is_repaired:
            raise InvalidPDF("The PDF is damaged or invalid.")
        if document.needs_pass or document.metadata.get("encryption"):
            raise InvalidPDF("Upload a PDF without encryption or a password.")
        if document.page_count > MAX_PAGES:
            raise InvalidPDF(f"Upload at most {MAX_PAGES} pages.")

        pages = []
        characters = 0
        for page in document:
            text = page.get_text("text", sort=True).replace("\x00", "")
            characters += len(text)
            if characters > MAX_CHARACTERS:
                raise InvalidPDF("Extracted text exceeds 100,000 characters.")
            pages.append(text)
        return pages


if __name__ == "__main__":
    if sys.platform.startswith("linux"):
        import resource

        # A small compressed file can expand into a much larger document.
        memory = 512 * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (memory, memory))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

    try:
        pages = extract(sys.stdin.buffer.read())
    except InvalidPDF as exc:
        json.dump({"error": str(exc)}, sys.stdout)
    else:
        json.dump({"pages": pages}, sys.stdout)
