"""A small in-memory demonstration. No vectors or queries are persisted."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from .chunking import Chunk, ChunkRequest, split_pages
from .download_model import MODEL_ID
from .embeddings import ModelUnavailable, cosine_similarity, get_embedder

router = APIRouter(tags=["Semantic search"])


class SearchRequest(ChunkRequest):
    query: str = Field(
        min_length=1, max_length=2000, examples=["How do I see stopped containers?"]
    )
    top_k: int = Field(default=3, ge=1, le=10)

    @field_validator("query")
    @classmethod
    def nonblank_query(cls, query: str) -> str:
        if not query.strip():
            raise ValueError("Enter a question")
        return query.strip()


class Match(BaseModel):
    score: float
    chunk: Chunk


class SearchResponse(BaseModel):
    model_id: str
    dimensions: int
    results: list[Match]


@router.post("/search/preview")
def semantic_preview(request: SearchRequest) -> SearchResponse:
    """Rank up to 32 passages from supplied pages by cosine similarity on the CPU."""
    try:
        chunks = split_pages(request)
        if len(chunks) > 32:
            raise ValueError("Preview at most 32 passages. Send fewer pages.")
        vectors = get_embedder().encode(
            [request.query] + [chunk.text for chunk in chunks]
        )
    except ModelUnavailable as exc:
        raise HTTPException(503, str(exc)) from None
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None

    results = [
        Match(score=cosine_similarity(vectors[0], vector), chunk=chunk)
        for chunk, vector in zip(chunks, vectors[1:], strict=True)
    ]
    results.sort(key=lambda result: result.score, reverse=True)
    return SearchResponse(
        model_id=MODEL_ID, dimensions=vectors.shape[1], results=results[: request.top_k]
    )
