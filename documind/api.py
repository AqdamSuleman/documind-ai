"""DocuMind's HTTP API. Start with uvicorn documind.api:app --port 3000."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel

from .chunks import router as chunks_router
from .config import configure_logging, load_settings
from .database import create_db_engine
from .documents import router as documents_router
from .semantic import router as semantic_router
from .uploads import router as uploads_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Share one connection pool across requests and close it on shutdown."""
    settings = load_settings()
    configure_logging(settings)
    engine = create_db_engine(settings) if settings.db_password else None
    app.state.engine = engine
    try:
        yield
    finally:
        if engine is not None:
            engine.dispose()


app = FastAPI(
    title="DocuMind AI",
    version="1.0.0",
    description="Upload documents, inspect their pages and passages, and try local semantic search.",
    lifespan=lifespan,
    redoc_url=None,
)
v1 = APIRouter(prefix="/api/v1")


@app.get("/", include_in_schema=False)
async def index() -> RedirectResponse:
    return RedirectResponse(url="/docs")


@app.exception_handler(RequestValidationError)
async def validation_error(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Keep field errors useful without echoing submitted values or JSON bodies."""
    detail = []
    for error in exc.errors():
        location = error["loc"]
        if error["type"] == "extra_forbidden":
            # Even an unexpected field name can contain private data.
            location = location[:-1]
        detail.append({"loc": location, "msg": error["msg"], "type": error["type"]})
    return JSONResponse(status_code=422, content={"detail": detail})


class HealthResponse(BaseModel):
    status: Literal["ok"]


@v1.get("/health", tags=["System"])
async def health() -> HealthResponse:
    """Confirm this API process can serve a request."""
    return HealthResponse(status="ok")


v1.include_router(documents_router)
v1.include_router(uploads_router)
v1.include_router(chunks_router)
v1.include_router(semantic_router)
app.include_router(v1)
