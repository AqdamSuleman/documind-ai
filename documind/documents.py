"""Versioned HTTP operations for document metadata."""

from collections.abc import Iterator
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from psycopg.errors import UndefinedTable
from sqlalchemy import func, select
from sqlalchemy.exc import OperationalError, ProgrammingError
from sqlalchemy.orm import Session

from .database import DocumentRow, SourceRow
from .models import Document, DocumentMetadata, DocumentPages, DocumentSummary

router = APIRouter(prefix="/documents", tags=["Documents"])


def get_session(request: Request) -> Iterator[Session]:
    """One session per request. Closing it rolls back any uncommitted work."""
    engine = request.app.state.engine
    if engine is None:
        raise HTTPException(503, "Document storage is not configured.")
    try:
        with Session(engine, expire_on_commit=False) as session:
            yield session
    except OperationalError:
        raise HTTPException(503, "Document storage is unavailable.") from None
    except ProgrammingError as exc:
        if isinstance(exc.orig, UndefinedTable):
            raise HTTPException(503, "Document storage needs a migration.") from None
        raise


DatabaseSession = Annotated[Session, Depends(get_session)]


def find_document(
    session: Session, document_id: UUID, *, lock: bool = False
) -> DocumentRow:
    """Lock rows being changed so concurrent updates and deletes cannot race."""
    row = session.get(DocumentRow, document_id, with_for_update=lock)
    if row is None:
        raise HTTPException(404, "Document not found.")
    return row


@router.post("/validate")
async def validate_document_metadata(metadata: DocumentMetadata) -> DocumentMetadata:
    """Check metadata without connecting to PostgreSQL or saving anything."""
    return metadata


@router.post("", status_code=201)
def create_document(metadata: DocumentMetadata, session: DatabaseSession) -> Document:
    """Save metadata and return the generated document ID."""
    document = Document(**metadata.model_dump())
    session.add(DocumentRow(**document.model_dump()))
    session.commit()
    return document


@router.get("")
def list_documents(
    session: DatabaseSession,
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[DocumentSummary]:
    """List metadata and page counts without returning file bytes or text."""
    query = (
        select(
            DocumentRow.id,
            DocumentRow.filename,
            DocumentRow.size_bytes,
            SourceRow.media_type,
            func.cardinality(SourceRow.pages).label("page_count"),
        )
        .outerjoin(SourceRow)
        .order_by(DocumentRow.filename, DocumentRow.id)
        .limit(limit)
        .offset(offset)
    )
    return [DocumentSummary(**row) for row in session.execute(query).mappings()]


@router.get("/{document_id:uuid}/pages")
def get_pages(document_id: UUID, session: DatabaseSession) -> DocumentPages:
    """Read the original extracted text in page order, including blank pages."""
    query = (
        select(
            DocumentRow.id,
            DocumentRow.filename,
            DocumentRow.size_bytes,
            SourceRow.media_type,
            SourceRow.pages,
        )
        .join(SourceRow)
        .where(DocumentRow.id == document_id)
    )
    row = session.execute(query).mappings().one_or_none()
    if row is None:
        raise HTTPException(404, "No uploaded file found for this document.")
    return DocumentPages(**row)


@router.get("/{document_id:uuid}")
def get_document(document_id: UUID, session: DatabaseSession) -> Document:
    """Retrieve one metadata record by ID."""
    row = find_document(session, document_id)
    return Document.model_validate(row, from_attributes=True)


@router.put("/{document_id:uuid}")
def update_document(
    document_id: UUID, metadata: DocumentMetadata, session: DatabaseSession
) -> Document:
    """Replace a metadata-only record. Uploaded file details are immutable."""
    row = find_document(session, document_id, lock=True)
    if session.get(SourceRow, document_id) is not None:
        raise HTTPException(409, "Cannot overwrite an uploaded file's metadata.")
    row.filename = metadata.filename
    row.size_bytes = metadata.size_bytes
    session.commit()
    return Document.model_validate(row, from_attributes=True)


@router.delete("/{document_id:uuid}", status_code=204)
def delete_document(document_id: UUID, session: DatabaseSession) -> None:
    """Delete a document, its uploaded file, extracted pages and passages."""
    session.delete(find_document(session, document_id, lock=True))
    session.commit()
