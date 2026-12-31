# DocuMind AI

**Project goal** · Production-Grade Hybrid RAG Documentation Assistant with Citations, Automated Evaluations and Latency Analytics

Over 20 steps, this project explores how an assistant can combine keyword search with search by meaning, cite technical documentation, and measure answer quality and latency. Retrieval-augmented generation (RAG) means finding useful passages and giving them to a model along with the question.

**Days 01–07 complete.** [Upload a PDF, TXT or Markdown file](README.md#upload-a-document) to save its original bytes, extracted pages and searchable passages in PostgreSQL. You can inspect each passage and its source page.

The [search demo](README.md#semantic-search) ranks pages supplied in the request. Ask “How can I see stopped containers?” and DocuMind can find the passage about containers that have *exited*. Searching the whole library and generating answers come later.

## Run the project

Use Python 3.11 or newer and uv. Docker with Compose v2 is needed only for the PostgreSQL setup below. The setup was tested on Linux with Python 3.12.14, uv 0.13.9 and PostgreSQL 17. No GPU, paid service or API key is required.

```bash
git clone https://github.com/AqdamSuleman/documind-ai.git
cd documind-ai
```

### Semantic search

Run these commands from the project root. You can skip the database setup for this demo.

```bash
uv sync --locked
uv run --locked python -m documind.download_model
uv run --locked uvicorn documind.api:app --port 3000
```

The first download fetches about 91 MB from [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) (Apache 2.0). The downloader verifies the files and keeps them in `.models/`. ONNX Runtime runs the model locally on the CPU. Subsequent searches work offline.

Open [Swagger UI](http://127.0.0.1:3000/docs), expand **POST /api/v1/search/preview**, select **Try it out** and **Execute**. The prefilled example should put the Docker passage first. To search the [two-page sample](examples/pages.json) instead, run this in a second terminal from the project root.

```bash
python3 -c 'import json
with open("examples/pages.json") as f:
    request = json.load(f)
request.update(query="How can I see stopped containers?", top_k=1)
print(json.dumps(request))' | curl -fsS http://127.0.0.1:3000/api/v1/search/preview \
  -H 'Content-Type: application/json' --data-binary @-
```

Look for **Container status** on page 1 and the command `docker ps -a`. The model represents each question and passage with 384 numbers. Higher cosine scores indicate closer matches. The score does not tell you the probability that a passage answers your question.

The preview ranks up to 32 passages in memory and keeps no search history. Set `top_k` from 1 to 10 (default 3). Each question and passage must fit 256 model tokens, including special tokens. A token can be part of a word. If the request exceeds this limit, the API returns 422. Shorten the question or reduce `chunk_size`, which counts characters. A missing or damaged model returns 503. Rerun the download command to repair it.

### PostgreSQL setup

Stop the demo server with Ctrl+C before starting another server on port 3000. From the project root, install the dependencies and generate a local database password once. This POSIX shell example appends a random password to the ignored `.env` file only if the setting is absent. If you already have a password for this database, keep it.

```bash
uv sync --locked
if ! grep -q '^DOCUMIND_DB_PASSWORD=' .env 2>/dev/null; then
  (umask 077; python3 -c "import secrets; print('DOCUMIND_DB_PASSWORD=' + secrets.token_hex(24))" >> .env)
fi
```

Start PostgreSQL, apply pending table changes and start the API. These commands can be repeated.

```bash
docker compose up -d --wait db
uv run --locked alembic upgrade head
uv run --locked uvicorn documind.api:app --port 3000
```

Open [Swagger UI](http://127.0.0.1:3000/docs). Use **Upload Document** to send a file or **Create Document** to save metadata only. Use synthetic examples only. This development API has no user authentication.

Press Ctrl+C to stop the API. Use `docker compose stop db` to stop PostgreSQL. The named volume `postgres_data` keeps the records. Avoid deleting that volume or changing the password after initialization. For this local setup the database listens only on the host's loopback interface.

Swagger UI loads its browser assets from a CDN. Once dependencies are installed, you can call the local API and read its [OpenAPI schema](http://127.0.0.1:3000/openapi.json) offline.

### Upload a document

With [PostgreSQL and the API running](README.md#postgresql-setup), expand **POST /api/v1/documents/upload** in Swagger. Choose **Try it out**, select [container-guide.md](examples/container-guide.md) and click **Execute**. Use the returned `id` in **Get Pages** and **Get Chunks**. You should see one page and two passages, headed “Container status” and “Container logs”.

Alternatively, run these commands from the project root in another terminal. Keep the same shell for the following steps.

```bash
docs=http://127.0.0.1:3000/api/v1/documents
uploaded=$(curl -fsS "$docs/upload" -F 'file=@examples/container-guide.md')
id=$(printf '%s' "$uploaded" | python3 -c 'import json, sys; print(json.load(sys.stdin)["id"])')
curl -fsS "$docs/$id/pages"
curl -fsS "$docs/$id/chunks"
```

To search this example, first download [MiniLM](README.md#semantic-search). Pass the extracted pages to the existing search preview. The top match should include `docker ps -a` on page 1.

```bash
curl -fsS "$docs/$id/pages" | python3 -c 'import json, sys
pages = json.load(sys.stdin)["pages"]
print(json.dumps(dict(pages=pages, query="How can I see stopped containers?", top_k=1)))' \
  | curl -fsS http://127.0.0.1:3000/api/v1/search/preview \
      -H 'Content-Type: application/json' --data-binary @-
```

To remove this example, run `curl -i -X DELETE "$docs/$id"`. Deleting a document also removes its original file, pages and passages.

**Upload limits**

- Send one file per request, up to 5 MiB, 100 pages, 100,000 extracted characters and 1,000 passages. Larger files return 413. Unsupported extensions or mismatched media types return 415.
- Use a text-based, unencrypted PDF or UTF-8 `.txt`, `.md` or `.markdown`. Text files count as one page. Blank PDF pages keep their place. Empty files, image-only PDFs, damaged documents and text over the processing limits return 422. Scans need OCR before upload.
- PostgreSQL stores the file under its document ID. The filename is only a label. A unique SHA-256 hash prevents storing identical bytes twice, even under a different name. A duplicate returns 409.
- An upload's filename and size come from the file. To change passage boundaries, send the exact `pages` array from **Get Pages** to **Replace Chunks** with new splitting options. Attempts to overwrite the source metadata or substitute other text return 409.

PDF extraction runs locally in a separate process with a 12-second timeout and a 512 MiB memory limit on Linux. [PyMuPDF](https://pymupdf.readthedocs.io/) offers an open-source AGPLv3 licence and a commercial licence. Review the terms before redistribution or deployment.

## API v1

| Method | Path | Successful response |
| --- | --- | --- |
| GET | `/api/v1/health` | HTTP 200 with `{"status":"ok"}` when the API process responds |
| POST | `/api/v1/documents/validate` | HTTP 200 with the validated filename and size. No file is transferred or saved. |
| POST | `/api/v1/documents` | HTTP 201 with saved metadata and a new UUID |
| POST | `/api/v1/documents/upload` | HTTP 201 with the file's ID, name, size, media type and page count |
| GET | `/api/v1/documents` | Summaries ordered by filename and ID. Default `limit=25` (1–100) and `offset=0`. |
| GET | `/api/v1/documents/{document_id}` | HTTP 200 with the saved metadata |
| GET | `/api/v1/documents/{document_id}/pages` | Source details and extracted text in page order. Metadata-only records return 404. |
| PUT | `/api/v1/documents/{document_id}` | Replace the filename and size on a metadata-only record |
| DELETE | `/api/v1/documents/{document_id}` | HTTP 204 with an empty response after deletion |
| POST | `/api/v1/chunks/preview` | Preview ordered passages without writing to the database |
| PUT | `/api/v1/documents/{document_id}/chunks` | Replace the saved passages for an existing document in one transaction |
| GET | `/api/v1/documents/{document_id}/chunks` | Read the passages in source order |
| POST | `/api/v1/search/preview` | Rank passages from the supplied pages by similarity to a question |

### Compare passage boundaries

The [two-page example](examples/pages.json) contains four short topics. Run this from the project root while the API is running.

```bash
curl -fsS http://127.0.0.1:3000/api/v1/chunks/preview \
  -H 'Content-Type: application/json' --data-binary @examples/pages.json
```

With `strategy` set to `heading`, the example yields four passages. Change it to `fixed` in Swagger to get two for the same text and 240-character limit. Heading mode respects Markdown headings outside fenced code. Long sections split near a space or newline when possible. Overlap never crosses pages or sections.

Enter pages in order, using an empty string for a blank page. Page numbers start at 1. Chunk indexes and character offsets start at 0. The end offset is exclusive. Offsets refer to the cleaned page after normalizing line endings, removing null characters and trimming trailing whitespace and blank edge lines. Code indentation is preserved.

Requests accept up to 100 pages, 100,000 characters and 1,000 resulting chunks. Set `chunk_size` to 1–2,000 characters and `overlap` below that size. Use the same JSON with the PUT route to save passages. Replacement creates new passage IDs. Deleting the parent document deletes its passages. Use sample text only on the development server.

### Try the API

These two checks work even without a database. Run them from a second terminal.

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

### Save a record and check persistence

In the same shell, save an example, replace its metadata, restart PostgreSQL and read it back. The ID stays the same. The last command removes only this example.

```bash
url=http://127.0.0.1:3000/api/v1/documents
record=$(curl -fsS "$url" -H 'Content-Type: application/json' \
  -d '{"filename":"docker-guide.md","size_bytes":2048}')
id=$(printf '%s' "$record" | python3 -c 'import json, sys; print(json.load(sys.stdin)["id"])')

curl -fsS -X PUT "$url/$id" -H 'Content-Type: application/json' \
  -d '{"filename":"docker-guide-v2.md","size_bytes":4096}'
docker compose restart db
docker compose up -d --wait db
curl -fsS "$url/$id"
curl -i -X DELETE "$url/$id"
```

An unknown ID returns 404. A missing database configuration, unavailable PostgreSQL instance or missing table returns 503 on storage routes. Check `docker compose ps` and `uv run --locked alembic current`. The current migration should report `0003 (head)`.

```mermaid
flowchart LR
    A[JSON request] --> B[FastAPI and Pydantic]
    U[File upload] --> P[Validate and extract pages]
    P --> T[Split into passages]
    T --> D
    B -->|Validate only| C[Return checked fields]
    B -->|Save or retrieve| D[SQLAlchemy session]
    D --> E[(PostgreSQL)]
    F[Alembic migrations] -->|Define tables| E
```

## Configuration

The app reads optional settings from a UTF-8 `.env` in the current working directory. Use [.env.example](.env.example) as a template. Process environment variables take precedence over file values. Missing settings use defaults.

| Variable | Default | Accepted values |
| --- | --- | --- |
| `DOCUMIND_ENVIRONMENT` | `development` | `development`, `test`, `production` |
| `DOCUMIND_LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` |
| `DOCUMIND_DB_HOST` | `127.0.0.1` | PostgreSQL hostname for the Python process |
| `DOCUMIND_DB_PORT` | `5432` | Host port from 1 to 65535 |
| `DOCUMIND_DB_NAME` | `documind` | Database name |
| `DOCUMIND_DB_USER` | `documind` | Local PostgreSQL user |
| `DOCUMIND_DB_PASSWORD` | Unset | Required for Compose, migrations and storage routes. Keep it private. |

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

`DocumentMetadata` accepts a nonblank, printable filename of up to 255 characters without a directory path and a nonnegative integer byte count that fits a signed 64-bit database column. `Document` adds a UUID. Constructing these Python models on its own does not open files or write to PostgreSQL.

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

The default suite skips tests that need PostgreSQL or model files. To enable either group, set its flag to 1. After completing both setup sections, run the full suite and check for differences between SQLAlchemy and the actual tables.

```bash
DOCUMIND_TEST_POSTGRES=1 DOCUMIND_TEST_MODEL=1 uv run --locked python -m unittest discover -s tests -v
uv run --locked alembic check
```

FastAPI's TestClient runs requests in memory. The PostgreSQL tests create their own example records and clean them up. Model tests use the downloaded MiniLM files. No separate API server is needed.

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
│   ├── chunking.py      Page cleaning and splitting
│   ├── chunks.py        Preview and storage routes
│   ├── config.py        Shared settings and logging
│   ├── database.py      PostgreSQL connection and table definition
│   ├── documents.py     Metadata routes and per-request sessions
│   ├── download_model.py  Download and verify the pinned MiniLM files
│   ├── embeddings.py    Local vectors and cosine similarity
│   ├── exceptions.py    Application and configuration errors
│   ├── models.py        Document metadata and identity
│   ├── parsing.py       Check file types and extract text
│   ├── pdf_reader.py    Read PDFs in a separate process
│   ├── semantic.py      Rank supplied passages in memory
│   └── uploads.py       Save files, pages and passages together
├── examples/            Original text for local demos
├── tests/
│   ├── test_api.py      Health, validation, versioning and docs
│   ├── test_chunking.py Passage boundaries and provenance
│   ├── test_config.py   Defaults, overrides and errors
│   ├── test_embeddings.py  Similarity, batching and search results
│   ├── test_models.py   Metadata validation and UUIDs
│   ├── test_postgres.py Opt-in PostgreSQL integration checks
│   ├── test_startup.py  Command-line checks
│   └── test_uploads.py  File validation, parsing, storage and search
├── migrations/          Alembic environment and versioned table changes
├── alembic.ini          Migration directory settings
├── compose.yaml         Local PostgreSQL service and persistent volume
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

Git ignores `.venv/`, `.models/`, local environment files, `data/private/` and `uploads/`. Keep credentials and private documents out of version control. Review staged changes before committing, even for ignored paths that were previously tracked.

[Latest checkpoint](PROGRESS.md) · [Full roadmap](ROADMAP.md) · [Study notes](LEARNING.md)
