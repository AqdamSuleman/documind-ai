"""Preview, replace and retrieve passages for an existing document."""

from uuid import UUID

from fastapi import APIRouter, HTTPException
from sqlalchemy import delete, select

from .chunking import Chunk, ChunkRequest, StoredChunk, TooManyChunks, split_pages
from .database import ChunkRow, SourceRow
from .documents import DatabaseSession, find_document

router = APIRouter(tags=["Chunks"])


@router.post("/chunks/preview")
def preview_chunks(request: ChunkRequest) -> list[Chunk]:
    """Try fixed or heading-aware splitting without saving the text."""
    try:
        return split_pages(request)
    except TooManyChunks as exc:
        raise HTTPException(422, str(exc)) from None


def chunk_rows(document_id: UUID, chunks: list[Chunk]) -> list[ChunkRow]:
    return [ChunkRow(document_id=document_id, **chunk.model_dump()) for chunk in chunks]


@router.put("/documents/{document_id:uuid}/chunks")
def replace_chunks(
    document_id: UUID, request: ChunkRequest, session: DatabaseSession
) -> list[StoredChunk]:
    """Replace one document's passages in a single transaction."""
    chunks = preview_chunks(request)
    find_document(session, document_id, lock=True)
    source = session.get(SourceRow, document_id)
    if source is not None and source.pages != request.pages:
        raise HTTPException(409, "Use the original extracted pages for this upload.")
    session.execute(delete(ChunkRow).where(ChunkRow.document_id == document_id))
    rows = chunk_rows(document_id, chunks)
    session.add_all(rows)
    session.flush()
    result = [StoredChunk.model_validate(row, from_attributes=True) for row in rows]
    session.commit()
    return result


@router.get("/documents/{document_id:uuid}/chunks")
def get_chunks(document_id: UUID, session: DatabaseSession) -> list[StoredChunk]:
    """Read saved passages in their original order."""
    find_document(session, document_id)
    query = (
        select(ChunkRow)
        .where(ChunkRow.document_id == document_id)
        .order_by(ChunkRow.chunk_index)
    )
    return [
        StoredChunk.model_validate(row, from_attributes=True)
        for row in session.scalars(query)
    ]
