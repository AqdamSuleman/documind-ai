# DocuMind AI

**Project goal** · Production-Grade Hybrid RAG Documentation Assistant with Citations, Automated Evaluations and Latency Analytics

Over 20 steps, this project explores how an assistant can combine keyword search with search by meaning, cite technical documentation, and measure answer quality and latency. Retrieval-augmented generation (RAG) means finding useful passages and giving them to a model along with the question.

**Day 03 of 20 · FastAPI backend.** The HTTP API checks service health and validates document metadata in memory. You can try both endpoints in Swagger UI. Uploads, storage, search and generation are planned for later milestones.

## Run the project

Use Python 3.11 or newer and uv. The tested setup uses Python 3.12.14 and uv 0.13.9 on Linux. The API needs no GPU, paid service or API key.

```bash
git clone https://github.com/AqdamSuleman/documind-ai.git
cd documind-ai
```

From the project root, install the locked dependencies and start the local server.

```bash
uv sync --locked
uv run --locked uvicorn documind.api:app --port 3000
```

Open [Swagger UI](http://127.0.0.1:3000/docs). Expand an endpoint, select **Try it out**, then **Execute**. The POST example is ready to run. Press Ctrl+C in the terminal to stop the server.

Swagger UI loads its browser assets from a CDN. Once dependencies are installed, you can call the local API and read its [OpenAPI schema](http://127.0.0.1:3000/openapi.json) offline.

## API v1

| Method | Path | Successful response |
| --- | --- | --- |
| GET | `/api/v1/health` | HTTP 200 with `{"status":"ok"}` when the API process responds |
| POST | `/api/v1/documents/validate` | HTTP 200 with the validated filename and size. No file is transferred or saved. |

To try both routes from a second terminal, run these commands in a POSIX shell.

```bash
curl -sS http://127.0.0.1:3000/api/v1/health

curl -sS http://127.0.0.1:3000/api/v1/documents/validate \
  -H 'Content-Type: application/json' \
  -d '{"filename":" docker-guide.md ","size_bytes":2048}'
```

The second command returns the filename with surrounding spaces removed.

```json
{"filename":"docker-guide.md","size_bytes":2048}
```

Change `size_bytes` to `-1` to try an error. HTTP 422 means the request failed validation. The `detail` list identifies the field, message and error type without echoing the submitted values.

FastAPI defines the routes and generates the OpenAPI schema. Uvicorn serves HTTP requests. The POST route uses the existing Pydantic model for both input and output.

## Configuration

The app reads optional settings from a UTF-8 `.env` in the current working directory. Use [.env.example](.env.example) as a template. Process environment variables take precedence over file values. Missing settings use defaults.

| Variable | Default | Accepted values |
| --- | --- | --- |
| `DOCUMIND_ENVIRONMENT` | `development` | `development`, `test`, `production` |
| `DOCUMIND_LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` |

To check configuration without starting a server, run the command below in a POSIX shell.

```bash
DOCUMIND_ENVIRONMENT=test DOCUMIND_LOG_LEVEL=DEBUG uv run --locked python -m documind
```

The startup check sends logs to standard error and prints `DocuMind AI | Startup check passed.` on standard output. An invalid setting such as `DOCUMIND_LOG_LEVEL=VERBOSE` makes this command exit with code 2. The API also validates settings before accepting requests.

```mermaid
flowchart LR
    A[Defaults] --> B[Optional .env]
    B --> C[Process environment]
    C --> D{Valid settings?}
    D -->|Yes| E[Configure logging and report success]
    D -->|No| F[Show configuration error and exit 2]
```

## Document metadata

`DocumentMetadata` accepts a nonblank, printable filename of up to 255 characters without a directory path and a nonnegative integer byte count. `Document` adds a UUID. Neither model opens files or stores data.

```python
from documind.models import Document

document = Document(filename="docker-guide.md", size_bytes=2048)
print(document.filename, document.id)
```

## Run checks

```bash
uv run --locked python -m unittest discover -s tests -v
uv pip check
```

The tests cover settings, document models, logging, startup, HTTP responses and the generated schema. FastAPI's TestClient uses the development dependency `httpx2` to run requests in memory. No running server is needed.

## Planned question flow

For a question such as “Does `docker ps --all` include stopped containers?”, keyword search can match `--all`. Search by meaning can find passages about containers that have exited. The assistant will combine these results and show the evidence behind its answer.

```mermaid
flowchart TD
    Docs[Technical documents] --> P[Passages with source locations]
    P --> K[Keyword search]
    P --> S[Semantic search]
    Q[Question] --> K
    Q --> S
    K --> R[Combine and rerank passages]
    S --> R
    R --> E{Enough evidence?}
    E -->|Yes| G[Question and passages go to a language model]
    G --> A[Answer with checkable citations]
    E -->|No| F[Explain what the sources do not cover]
```

## Repository guide

```text
documind-ai/
├── documind/
│   ├── __init__.py      Python package
│   ├── __main__.py      Command-line startup check
│   ├── api.py           FastAPI app, versioned routes and HTTP errors
│   ├── config.py        Shared settings and logging
│   ├── exceptions.py    Application and configuration errors
│   └── models.py        Document metadata and identity
├── tests/
│   ├── test_api.py      Health, validation, versioning and docs
│   ├── test_config.py   Defaults, overrides and errors
│   ├── test_models.py   Metadata validation and UUIDs
│   └── test_startup.py  Command-line checks
├── uv.lock              Resolved package versions and hashes
├── pyproject.toml       Project metadata and dependency list
├── .env.example         Safe configuration template
├── .gitignore           Files Git should leave local
├── README.md            Setup and current behaviour
├── ROADMAP.md           All 20 steps and acceptance criteria
├── PROGRESS.md          Evidence and next checkpoint
├── LEARNING.md          Lessons, exercises and interview practice
└── AGENTS.md            Instructions for future sessions
```

Git ignores `.venv/`, local environment files, `data/private/` and `uploads/`. Keep credentials and private documents out of version control. Review staged changes before committing, even for ignored paths that were previously tracked.

[Latest checkpoint](PROGRESS.md) · [Full roadmap](ROADMAP.md) · [Study notes](LEARNING.md)
