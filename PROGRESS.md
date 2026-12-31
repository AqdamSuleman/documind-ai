# DocuMind AI checkpoint

## Day 05 completed after Day 07 · Document upload and parsing

| Track | Status |
| --- | --- |
| Implementation | 7 of 20 steps complete (Days 01–07). |
| Learning assessment | Deferred to separate study sessions. No assessment recorded. |
| GitHub | [AqdamSuleman/documind-ai](https://github.com/AqdamSuleman/documind-ai) · `main` |
| Next checkpoint | Day 08 · Vector database integration, pending an explicit request to continue. |

## Day 05 · 2026-12-31 to 2027-01-01 (Asia/Kolkata)

Rechecked all 45 tests at [Day 07](https://github.com/AqdamSuleman/documind-ai/commit/944cf09730c9a21043c7b8cca4c55417984e236d). Completed the skipped upload step using the existing passage splitter and search preview.

- [Upload](documind/uploads.py) accepts one PDF, TXT or Markdown file up to 5 MiB. [Validation](documind/parsing.py) checks filenames, media types and bytes. [PyMuPDF](documind/pdf_reader.py) reads text in a separate process. Encrypted PDFs and scans without text are unsupported.
- [Migration 0003](migrations/versions/0003_document_sources.py) links original bytes and ordered page text to a document. PostgreSQL enforces unique SHA-256 hashes. [Document routes](documind/documents.py) list records, show pages and delete the source and passages with their parent.
- [Upload tests](tests/test_uploads.py) cover invalid files, duplicate requests, blank pages, source integrity, deletion and semantic search. Simultaneous identical uploads returned 201 and 409 with a single saved document.

### Reproduce Day 05

Use the [database setup](README.md#postgresql-setup) and run the following from the repository root.

```bash
uv sync --locked
uv run --locked alembic upgrade head
uv run --locked alembic check
uv run --locked python -m documind.download_model
DOCUMIND_TEST_POSTGRES=1 DOCUMIND_TEST_MODEL=1 uv run --locked python -W error -m unittest discover -s tests -q
uv pip check
```

All 57 tests passed, including the 12 upload tests. Ruff and Alembic checks passed. A disposable database preserved an existing document and passage through the 0002 → 0003 → 0002 → 0003 migration sequence.

Chromium displayed 13 Swagger operations and uploaded a three-page PDF (201). The blank middle page stayed in place. Passing its pages to MiniLM returned the Docker passage on page 3. The [Markdown example](examples/container-guide.md) yielded two passages. Deleting the test documents left no records. Search still ranks supplied text in memory.

Checkpoint message · `feat: upload and parse PDF, text and Markdown documents`

## Day 07 · 2026-12-31 (Asia/Kolkata)

Continued from [Day 06](https://github.com/AqdamSuleman/documind-ai/commit/8c6f21b9badd61d587e7520c9635cacaef80a4a8) after verifying all 35 tests. The [semantic search demo](README.md#semantic-search) ranks passages from the supplied pages in memory. It does not search stored documents or generate answers.

- Added [a one-time download](documind/download_model.py) with pinned file checksums and [local embeddings](documind/embeddings.py) using ONNX Runtime, Tokenizers and NumPy. MiniLM runs on the CPU. Downloaded files stay outside Git.
- Added [the preview route](documind/semantic.py) and [ten tests](tests/test_embeddings.py). Checked 384 dimensions, unit vector length, consistent results across batch sizes and rejection of overlong input.
- All 45 tests passed with PostgreSQL and the real model enabled. Chromium displayed ten Swagger operations. Both preview requests returned HTTP 200. The [sample](examples/pages.json) split into four passages.

### Reproduce Day 07

With the [local database](README.md#postgresql-setup) migrated, run the following from the project root.

```bash
uv sync --locked
uv run --locked python -m documind.download_model
DOCUMIND_TEST_POSTGRES=1 DOCUMIND_TEST_MODEL=1 uv run --locked python -W error -m unittest discover -s tests -q
```

These three sample questions are candidates for a later evaluation. Each returned the expected passage first on the two-page example.

| Question | Top passage | Page |
| --- | --- | --- |
| How can I see stopped containers? | Container status | 1 |
| How do I back up a PostgreSQL database? | Database backups | 2 |
| How can I isolate Python dependencies? | Python environments | 2 |

## Day 06 · 2026-12-31 (Asia/Kolkata)

Rechecked all 27 prior tests at [c921875](https://github.com/AqdamSuleman/documind-ai/commit/c921875852c7702e671023dca48e63a43b849277). The requested sequence skips Day 05. Input is ordered page text, with no file upload or parser.

- Added [cleaning and splitting](documind/chunking.py), [preview and storage routes](documind/chunks.py), and [migration 0002](migrations/versions/0002_create_chunks.py). The API saves one ordered set of passages per document.
- [Sample text](examples/pages.json) yielded 2 fixed windows and 4 heading-aware sections. Verified page numbering, overlap, offsets, replacement, isolation between documents and cascading deletion.
- Ran `uv run --locked alembic upgrade head` and `uv run --locked alembic check`. Upgrading, downgrading to 0001 and upgrading again passed on a disposable database.
- All 35 tests passed with `DOCUMIND_TEST_POSTGRES=1 uv run --locked python -W error -m unittest discover -s tests -q` on both databases. Ruff checks passed. No new runtime dependencies.

## Day 04 · 2026-12-31 (Asia/Kolkata)

Rechecked all 21 Day 03 tests, the startup command, health endpoint and Swagger page at [b470230](https://github.com/AqdamSuleman/documind-ai/commit/b47023002dc728c9c3ba651f12cdf74f5c61042c).

- [Docker Compose](compose.yaml) runs PostgreSQL 17 on loopback with a named data volume. Database settings are documented in [.env.example](.env.example). Credentials stay local.
- [SQLAlchemy and Psycopg](documind/database.py) connect the API to the database. [Alembic](alembic.ini) tracks table changes, starting with [revision 0001](migrations/versions/0001_create_documents.py).
- The [document routes](documind/documents.py) create, read, replace and delete metadata. Validation still works without saving a record.
- Updated configuration, API startup, byte count limits, dependency locks, API tests, [PostgreSQL tests](tests/test_postgres.py) and the project guides.

### Reproduce Day 04

Use the [initial setup](README.md#run-the-project) to configure a private local password. Then run the following from the repository root.

```bash
uv sync --locked
docker compose up -d --wait db
uv run --locked alembic upgrade head
uv run --locked alembic check
DOCUMIND_TEST_POSTGRES=1 uv run --locked python -W error -m unittest discover -s tests -v
uv pip check
```

### Day 04 evidence

| Check | Observed result |
| --- | --- |
| Connection | PostgreSQL 17.12 reported healthy on the loopback port. The application connected successfully. |
| Migrations | Revision `0001` applied. Alembic found no schema differences. Upgrade, downgrade and re-upgrade passed on a separate disposable database. |
| API and persistence | Created a record (201), updated it (200), restarted the database container and verified its new server start time. A GET (200) returned the same UUID, updated filename and byte count. Deletion returned 204 and the next GET returned 404. |
| Automated checks | All 27 tests passed on both the working and clean installations with PostgreSQL enabled. Without the opt-in flag, 24 passed and 3 database tests were skipped. No test records remained. |
| Browser | Chromium rendered all six Swagger operations. |

The API stores metadata only. This local development setup has no application-level user authentication. Use synthetic examples. Uploading and parsing files remain Day 05 work.

Checkpoint message · `feat: persist document metadata with PostgreSQL and Alembic`

## Day 03 · 2026-12-31 (Asia/Kolkata)

Rechecked the Day 02 command, dependencies and all 13 existing tests at [3df3ad1](https://github.com/AqdamSuleman/documind-ai/commit/3df3ad1ceeaffc113e0a1039223def534b4518de) before starting.

- Added [the API](documind/api.py) with versioned health and metadata validation routes, a link from the root to Swagger UI, and validation responses that omit submitted values.
- Reused [document metadata](documind/models.py) with examples for Swagger. The [startup command](documind/__main__.py) and API use [shared settings and logging](documind/config.py).
- Added FastAPI and Uvicorn in `pyproject.toml` and updated `uv.lock`. The installed Starlette test client recommends `httpx2`, which is in the development group only.
- Added [eight API tests](tests/test_api.py). Updated the README, roadmap, study notes, development instructions and this checkpoint.

### Reproduce Day 03

```bash
uv sync --locked
uv run --locked python -m unittest discover -s tests -v
uv pip check
uv run --locked uvicorn documind.api:app --port 3000
```

Open [Swagger UI](http://127.0.0.1:3000/docs) on the server machine or run the [sample requests](README.md#api-v1) from a second terminal.

### Day 03 evidence

| Check | Observed result |
| --- | --- |
| Local server | A clean `uv sync --locked --no-dev` installation served both routes and `/docs`. Invalid configuration prevented startup. |
| Browser | Chromium rendered the two Swagger operations. Executing the GET and example POST returned 200. An invalid filename and negative size produced 422 with two field errors. |
| Automated checks | All 21 tests passed in the working and clean development environments with warnings treated as errors. `uv pip check` passed. |

The health route checks only the running API process. Validation accepts JSON metadata and performs no uploads or persistence. Swagger UI needs network access to load its browser assets.

Checkpoint message · `feat: add versioned FastAPI health and metadata validation routes`

## Day 02 · 2026-12-31 (Asia/Kolkata)

Rechecked the Day 01 startup command and test against the GitHub checkpoint [e39cba6](https://github.com/AqdamSuleman/documind-ai/commit/e39cba64db81229a0e529cabb2c701340bc6cad7) before continuing.

- Added `documind/config.py` with typed environment and log-level settings. Process variables override the optional UTF-8 `.env` file.
- Added `documind/models.py` with validated filenames, sizes and document UUIDs. No uploads, parsing or storage are implemented.
- Added `documind/exceptions.py` and updated `documind/__main__.py` to handle invalid settings, configure logging and preserve the default startup message.
- Updated `pyproject.toml`, `uv.lock` and `.env.example` for reproducible installation and local settings.
- Updated `tests/test_startup.py` and added `tests/test_config.py` and `tests/test_models.py`. Updated project instructions, roadmap, setup guide and review notes.

### Reproduce Day 02

```bash
uv sync --locked
uv run --locked python -m documind
uv run --locked python -m unittest discover -s tests -v
uv pip check
```

### Day 02 evidence

| Check | Observed result |
| --- | --- |
| Normal startup | Printed `DocuMind AI \| Startup check passed.` and exited 0. |
| Configuration precedence | A test file set `test`. A process override selected `production` in the debug log. |
| Invalid settings | An unsupported log level exited 2, listing allowed levels without the submitted value or traceback. |
| Unit and command-line tests | All 13 passed in the working environment and a clean environment. All 13 also passed with invalid process settings outside the tests. |
| Dependencies | `uv lock --check` and `uv pip check` passed on Python 3.12.14 with uv 0.13.9. |

Day 02 covered local models and settings. HTTP support followed in Day 03.

Checkpoint message · `feat: validate runtime settings and document metadata`

## Day 01 · 2026-12-30 (Asia/Kolkata)

Started from an empty workspace with no previous milestones. Inspected Debian 13, Python 3.12.14, Git, available memory and CPU. Used the built-in `venv` module. No GPU or external runtime packages are needed.

- Created `documind/__init__.py`, `documind/__main__.py` and `tests/test_startup.py` for a runnable package and one command-line test.
- Recorded metadata in `pyproject.toml` and local-file rules in `.gitignore` and `.env.example`.
- Wrote the [setup guide](README.md), [20-step roadmap](ROADMAP.md), [learning journal](LEARNING.md), [session instructions](AGENTS.md) and this checkpoint.
- Kept parsing, search, APIs, storage, inference and user interfaces outside the Day 01 implementation.

### Reproduce the checks at the Day 01 commit

Run from the repository root. Skip creation if the environment already exists.

```bash
python3 -m venv .venv
.venv/bin/python --version
.venv/bin/python -c "import sys; print(sys.prefix != sys.base_prefix)"
.venv/bin/python -m documind
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m pip check
git status --short --branch
```

### Evidence

- Python reported `Python 3.12.14`. The environment comparison returned `True`.
- The command exited with code 0 and printed `DocuMind AI | Startup check passed.`
- `test_module_starts` passed. One test ran, with zero failures or errors.
- `pip check` reported `No broken requirements found.`
- Importing `documind.__main__` produced no output.
- Recreated the environment in a fresh copy of the staged files. The startup command, test and dependency check passed again.
- Verified all 20 roadmap entries and acceptance sections, the 11 intended files and Git ignore rules. Only the startup package and its test contain Python code.

### Git and remaining work

Local setup used `git init -b main documind-ai`. The staged files passed `git diff --cached --check`. The checkpoint message is `chore: establish the DocuMind AI Python foundation and 20-day roadmap`.

The first remote check returned `Repository not found`. Once the empty repository existed, GitHub confirmed push access. No known application issues remain for this milestone. Use `git show --stat HEAD` to inspect the local snapshot. Confirm a push by comparing `git rev-parse HEAD` with the commit ID from `git ls-remote origin refs/heads/main`.

### Deferred Day 01 study

- [ ] Try the [greeting exercise](LEARNING.md#5-test-the-startup-contract) and explain the failing assertion.
- [ ] Practise the [nine interview questions](LEARNING.md#6-interview-practice). Record feedback only after the learner responds.
