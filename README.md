# DocuMind AI

**Project goal** · Production-Grade Hybrid RAG Documentation Assistant with Citations, Automated Evaluations and Latency Analytics

Over 20 steps, this project explores how an assistant can combine keyword search with search by meaning, cite technical documentation, and measure answer quality and latency. Retrieval-augmented generation (RAG) means finding useful passages and giving them to a model along with the question.

**Day 01 · Project foundation.** The current program prints a startup message and exits. You can run it offline with Python's standard library. Document search, model inference, a web API and the user interface are planned for later steps.

## Run the project

Use Python 3.11 or newer. The commands below were checked on Linux with Python 3.12.14. To get a fresh copy, run these commands.

```bash
git clone https://github.com/AqdamSuleman/documind-ai.git
cd documind-ai
```

If you already have a copy, start here in the folder containing `pyproject.toml`.

```bash
python3 -m venv .venv
.venv/bin/python -m documind
```

Create the environment once. On later runs, use just the second command.

```text
DocuMind AI | Startup check passed.
```

Run the startup test and verify installed requirements with the same interpreter.

```bash
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m pip check
```

On Windows PowerShell, create the environment with `py -m venv .venv` and use `.\.venv\Scripts\python.exe` in place of `.venv/bin/python`. No API key, GPU, package installation, or `.env` file is needed for this step.

## What runs today

```mermaid
flowchart LR
    A[".venv/bin/python -m documind"] --> B["documind/__main__.py"]
    B --> C["main()"]
    C --> D["Print one line and exit"]
```

The startup test launches the same command a developer uses. It checks the exit code, output and error stream.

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
│   └── __main__.py      Runnable entry point
├── tests/
│   └── test_startup.py  Command-line smoke test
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

Start with the [Day 01 lesson](LEARNING.md), check the [latest checkpoint](PROGRESS.md) or review the [full roadmap](ROADMAP.md).
