"""Validate, parse and save one upload in a single database transaction."""

from hashlib import sha256

from fastapi import APIRouter, HTTPException, UploadFile
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from .chunking import ChunkRequest, TooManyChunks, split_pages
from .chunks import chunk_rows
from .database import DocumentRow, SourceRow
from .documents import DatabaseSession
from .models import Document, DocumentSummary
from .parsing import UnsupportedFile, parse_file

router = APIRouter(prefix="/documents", tags=["Documents"])
MAX_FILE_BYTES = 5 * 1024 * 1024


@router.post(
    "/upload",
    status_code=201,
    max_body_size=MAX_FILE_BYTES + 16 * 1024,  # Allow for multipart headers.
    form_limits={"max_files": 1, "max_fields": 0},
    responses={
        409: {"description": "This file has already been uploaded."},
        413: {"description": "File exceeds 5 MiB."},
        415: {"description": "Unsupported or mismatched file type."},
        422: {"description": "Invalid filename or unreadable document."},
    },
)
def upload_document(file: UploadFile, session: DatabaseSession) -> DocumentSummary:
    """Save one text-based PDF, UTF-8 TXT or Markdown file up to 5 MiB."""
    data = file.file.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES:
        raise HTTPException(413, "Upload a file of at most 5 MiB.")
    if not data:
        raise HTTPException(422, "The file is empty.")
    try:
        document = Document(filename=file.filename or "", size_bytes=len(data))
    except ValidationError:
        raise HTTPException(422, "Supply a valid filename without a path.") from None

    try:
        media_type, pages = parse_file(document.filename, file.content_type, data)
        chunks = split_pages(ChunkRequest(pages=pages))
    except UnsupportedFile as exc:
        raise HTTPException(415, str(exc)) from None
    except TooManyChunks:
        raise HTTPException(422, "This document produces too many passages.") from None
    except ValidationError:
        raise HTTPException(422, "Cannot split the extracted pages.") from None
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None

    # Flush the parent first. The unique hash also catches concurrent uploads.
    session.add(DocumentRow(**document.model_dump()))
    session.flush()
    source = SourceRow(
        document_id=document.id,
        sha256=sha256(data).hexdigest(),
        media_type=media_type,
        original=data,
        pages=pages,
    )
    session.add(source)
    session.add_all(chunk_rows(document.id, chunks))
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        if exc.orig.diag.constraint_name == "uq_sources_sha256":
            raise HTTPException(409, "This file is already stored.") from None
        raise

    return DocumentSummary(
        **document.model_dump(), media_type=media_type, page_count=len(pages)
    )
