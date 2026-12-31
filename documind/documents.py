"""Versioned HTTP operations for document metadata."""

from collections.abc import Iterator
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from psycopg.errors import UndefinedTable
from sqlalchemy.exc import OperationalError, ProgrammingError
from sqlalchemy.orm import Session

from .database import DocumentRow
from .models import Document, DocumentMetadata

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


@router.get("/{document_id:uuid}")
def get_document(document_id: UUID, session: DatabaseSession) -> Document:
    """Retrieve one metadata record by ID."""
    row = find_document(session, document_id)
    return Document.model_validate(row, from_attributes=True)


@router.put("/{document_id:uuid}")
def update_document(
    document_id: UUID, metadata: DocumentMetadata, session: DatabaseSession
) -> Document:
    """Replace the filename and size while keeping the same ID."""
    row = find_document(session, document_id, lock=True)
    row.filename = metadata.filename
    row.size_bytes = metadata.size_bytes
    session.commit()
    return Document.model_validate(row, from_attributes=True)


@router.delete("/{document_id:uuid}", status_code=204)
def delete_document(document_id: UUID, session: DatabaseSession) -> None:
    """Delete the metadata record for one document."""
    session.delete(find_document(session, document_id, lock=True))
    session.commit()
