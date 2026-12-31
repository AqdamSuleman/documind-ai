"""Split already extracted pages, preserving offsets into each cleaned page."""

import re
from collections.abc import Iterator
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

Strategy = Literal["fixed", "heading"]
MAX_PAGES = 100
MAX_CHARACTERS = 100_000
MAX_CHUNKS = 1000


class ChunkRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    pages: list[str] = Field(
        min_length=1,
        max_length=MAX_PAGES,
        examples=[
            [
                "# Docker\nRun docker ps -a to include stopped containers.",
                "# Python\nCreate a virtual environment with python -m venv .venv.",
            ]
        ],
    )
    strategy: Strategy = "heading"
    chunk_size: int = Field(default=600, ge=1, le=2000)
    overlap: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def check_limits(self) -> "ChunkRequest":
        if self.overlap >= self.chunk_size:
            raise ValueError("Overlap must be smaller than chunk_size")
        if sum(map(len, self.pages)) > MAX_CHARACTERS:
            raise ValueError("Send at most 100,000 characters at once")
        if not any(clean_page(page).strip() for page in self.pages):
            raise ValueError("At least one page must contain text")
        return self


class Chunk(BaseModel):
    chunk_index: int
    page_number: int
    start_char: int
    end_char: int
    strategy: Strategy
    heading: str | None
    text: str


class StoredChunk(Chunk):
    id: UUID
    document_id: UUID


def clean_page(text: str) -> str:
    """Normalize line endings and trailing spaces, keeping code indentation."""
    text = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    return "\n".join(line.rstrip(" \t") for line in text.split("\n")).strip("\n")


def sections(text: str) -> Iterator[tuple[int, int, str | None]]:
    """Yield Markdown section boundaries, ignoring headings inside fenced code."""
    start = offset = 0
    heading = fence = None
    for line in text.splitlines(keepends=True):
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if fence:
            if line.strip().startswith(fence) and not line.strip().strip(fence[0]):
                fence = None
        elif marker:
            fence = marker.group(1)
        elif match := re.match(r"^ {0,3}#{1,6}[ \t]+(.+)", line):
            if offset > start:
                yield start, offset, heading
            start = offset
            heading = match.group(1).strip()[:255]
        offset += len(line)
    yield start, len(text), heading


class TooManyChunks(ValueError):
    """A small window or large overlap would create too many passages."""


def split_pages(request: ChunkRequest) -> list[Chunk]:
    """Return ordered windows. Never overlap across a page or section boundary."""
    chunks = []
    for page_number, page in enumerate(request.pages, start=1):
        text = clean_page(page)
        spans = (
            sections(text) if request.strategy == "heading" else [(0, len(text), None)]
        )
        for start, stop, heading in spans:
            while start < stop:
                end = min(start + request.chunk_size, stop)
                if request.strategy == "heading" and end < stop:
                    # Prefer whole words in long sections. Always advance past overlap.
                    lower = start + max(request.chunk_size // 2, request.overlap)
                    space = max(
                        text.rfind(" ", lower, end), text.rfind("\n", lower, end)
                    )
                    if space != -1:
                        end = space + 1
                passage = text[start:end]
                if passage.strip():
                    if len(chunks) >= MAX_CHUNKS:
                        raise TooManyChunks("Increase chunk_size or reduce overlap")
                    chunks.append(
                        Chunk(
                            chunk_index=len(chunks),
                            page_number=page_number,
                            start_char=start,
                            end_char=end,
                            strategy=request.strategy,
                            heading=heading,
                            text=passage,
                        )
                    )
                if end == stop:
                    break
                start = end - request.overlap
    return chunks
