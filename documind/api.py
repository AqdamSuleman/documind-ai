"""DocuMind's HTTP API. Start with uvicorn documind.api:app --port 3000."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel

from .config import configure_logging, load_settings
from .models import DocumentMetadata


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Reject invalid settings before the server accepts requests."""
    configure_logging(load_settings())
    yield


app = FastAPI(
    title="DocuMind AI",
    version="1.0.0",
    description="Check the API and validate document metadata without sending a file.",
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


@v1.post("/documents/validate", tags=["Documents"])
async def validate_document_metadata(metadata: DocumentMetadata) -> DocumentMetadata:
    """Return validated metadata. No document is uploaded, created or stored."""
    return metadata


app.include_router(v1)
