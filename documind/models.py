"""Document metadata only. No file access or persistence."""

from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DocumentMetadata(BaseModel):
    """Fields supplied when describing a document."""

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        hide_input_in_errors=True,
    )

    filename: str = Field(min_length=1, max_length=255, examples=["docker-guide.md"])
    # Match PostgreSQL's signed BIGINT range.
    size_bytes: int = Field(strict=True, ge=0, le=2**63 - 1, examples=[2048])

    @field_validator("filename")
    @classmethod
    def check_filename(cls, value: str) -> str:
        if not value.isprintable():
            raise ValueError("Filename cannot contain control characters")
        name = value.strip()
        if name in {"", ".", ".."} or "/" in name or "\\" in name:
            raise ValueError("Expected a nonblank filename without a directory path")
        return name


class Document(DocumentMetadata):
    """A document with an identity independent of its display name."""

    id: UUID = Field(default_factory=uuid4)


class DocumentSummary(Document):
    """The last two fields are null for records created without a file."""

    media_type: str | None
    page_count: int | None


class DocumentPages(Document):
    """One entry per source page, including blank pages."""

    media_type: str
    pages: list[str]
