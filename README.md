# DocuMind AI

**Project goal** · Production-Grade Hybrid RAG Documentation Assistant with Citations, Automated Evaluations and Latency Analytics

Over 20 steps, this project explores how an assistant can combine keyword search with search by meaning, cite technical documentation, and measure answer quality and latency. Retrieval-augmented generation (RAG) means finding useful passages and giving them to a model along with the question.

**Day 02 of 20 · Configuration and document metadata.** The command checks settings, configures logging and reports successful startup. Python models validate document metadata in memory. File handling, an HTTP API, search and generation are planned for later milestones.

## Run the project

Use Python 3.11 or newer and uv. The tested setup uses Python 3.12.14 and uv 0.13.9 on Linux. No API key, GPU or external service is required.

```bash
git clone https://github.com/AqdamSuleman/documind-ai.git
cd documind-ai
```

From a new or existing checkout, install the locked dependencies and run the startup check.

```bash
uv sync --locked
uv run --locked python -m documind
```

Expected output with default settings

```text
DocuMind AI | Startup check passed.
```

## Configuration

The app reads optional settings from a UTF-8 `.env` in the current working directory. Use [.env.example](.env.example) as a template. Process environment variables take precedence over file values. Missing settings use defaults.

| Variable | Default | Accepted values |
| --- | --- | --- |
| `DOCUMIND_ENVIRONMENT` | `development` | `development`, `test`, `production` |
| `DOCUMIND_LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` |

For a single run in a POSIX shell, enable debug output without editing any files.

```bash
DOCUMIND_ENVIRONMENT=test DOCUMIND_LOG_LEVEL=DEBUG uv run --locked python -m documind
```

Logs go to standard error. The startup message stays on standard output. An invalid setting such as `DOCUMIND_LOG_LEVEL=VERBOSE` exits with code 2 and lists the accepted options without printing the supplied value.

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

The tests cover settings precedence, safe error reporting, document validation, identity, logging and command exit codes. They run independently of your local settings.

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
│   ├── __main__.py      Startup and logging
│   ├── config.py        Validated settings
│   ├── exceptions.py    Application and configuration errors
│   └── models.py        Document metadata and identity
├── tests/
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
