# DocuMind AI learning journal

## Day 01 · From a question to a Python entry point

**Checkpoint** · First session, no previous implementation. The goal is to explain the future assistant, run a Python package in isolation, and save a Git snapshot. You need a terminal, Python and Git. Allow two to three hours, including practice.

| Time | Activity |
| --- | --- |
| 25 min | Trace the Docker example through the architecture. |
| 25 min | Create a virtual environment and locate its Python interpreter. |
| 30 min | Read the package and predict the output before running it. |
| 25 min | Run the smoke test and try the exercise. |
| 25 min | Review a Git snapshot and practise interview answers aloud. |

### 1. Why retrieve documents?

A language model predicts a response from its input. It may have never seen your manual or may remember an older version. **Retrieval-augmented generation (RAG)** gives the model relevant evidence at question time. Picture an open-book exam where you first find the relevant pages, then write the answer and identify which pages support it.

Suppose a Docker note says “By default, `docker ps` shows running containers. Use `docker ps -a` to show all containers, including stopped ones.” A reader asks “How can I see containers that already exited?”

| Stage | What happens in this example |
| --- | --- |
| Retrieve | Look up passages about containers. Keyword search matches literal terms. Semantic search can connect “exited” and “stopped”. |
| Combine and rerank | Merge overlapping lists and check which passages address the full question. This combination of search methods is called hybrid retrieval. |
| Augment | Put the question and a few selected passages into the model's input. Keep a link from each passage back to its source. |
| Generate | A supported answer is “Run `docker ps -a` to include stopped containers.” A citation should open the note that supports that claim. |
| Check the evidence | For “Why did my container crash?”, this note gives no cause. The assistant should say what information is missing. |

```mermaid
flowchart TD
    M[Manual] --> P[Passages with source IDs]
    P --> L[Literal term matches]
    P --> S[Meaning matches]
    Q[Question] --> L
    Q --> S
    L --> R[Combine, remove duplicates and rerank]
    S --> R
    R --> C{Sufficient evidence?}
    C -->|Yes| G[Generate from question and evidence]
    G --> A[Answer and linked passages]
    C -->|No| U[State the evidence gap]
```

The example is a walkthrough. No model or search engine has run yet. A correct passage can still be misread by the model. Later we will measure whether search found the right passage and whether the answer used it correctly as separate questions.

**Candidate for later review** · Keep the stopped-containers question and the crash-cause question together. The first has support in the example, the second does not. Verify both against a licensed source when building the dataset.

### 2. What runs on Day 01?

```mermaid
flowchart LR
    A["python3 -m venv .venv"] --> B[Project interpreter]
    B --> C["python -m documind"]
    C --> D["documind/__main__.py"]
    D --> E["main() prints one line"]
    E --> F[Exit code 0]
```

A **virtual environment** is a directory with an interpreter linked or copied from a base Python, a configuration file called `pyvenv.cfg`, and a separate directory for installed packages. Two projects can then use different versions of the same library. It shares the operating system and is not a security boundary.

From the folder containing `pyproject.toml`, run the following commands on Linux.

```bash
python3 -m venv .venv
.venv/bin/python -c "import sys; print(sys.executable); print(sys.prefix != sys.base_prefix)"
.venv/bin/python -m documind
```

The path should end in `.venv/bin/python`. The comparison prints `True` inside a virtual environment because the current Python environment has a different directory from its base installation. Activation with `source .venv/bin/activate` puts that environment's commands earlier in your shell's search path. Calling `.venv/bin/python` directly works without activation.

**Dependency management** means recording which packages the project relies on and installing compatible versions in the right environment. In `pyproject.toml`, `requires-python = ">=3.11"` declares the supported minimum to packaging tools and `dependencies = []` says we need no external runtime libraries yet. Running the module directly does not install dependencies or enforce that version field. A future library belongs here when a real feature needs it.

### 3. Two short readings

1. [Python tutorial, Virtual Environments and Packages](https://docs.python.org/3.12/tutorial/venv.html) — read 12.1 and 12.2. Focus on version conflicts, creating an environment and activation.
2. Optional [Pro Git, Recording Changes to the Repository](https://git-scm.com/book/en/v2/Git-Basics-Recording-Changes-to-the-Repository) — read “Checking the Status of Your Files”, “Tracking New Files” and “Committing Your Changes”.

### 4. Read the implementation

Open [the repository map](README.md#repository-guide) and [the entry point](documind/__main__.py). Python treats `documind/` as a regular package because it contains `__init__.py`. With `-m documind`, Python finds that package and runs `__main__.py` as the program.

```python
def main() -> None:
    print("DocuMind AI | Startup check passed.")


if __name__ == "__main__":
    main()
```

- `def` defines a function. The parentheses show it needs no arguments. `-> None` tells readers and type checkers it returns no useful value.
- `print` writes to standard output. Printing a line and returning a value are different operations.
- Python sets `__name__` to `"__main__"` for the running program. The `if` guard keeps imports quiet, so another module can import the function without triggering its output.
- `.env.example` explains how to document settings safely. Nothing reads a settings file today.

**Git basics** · A working tree is the set of files you edit. The staging area holds the versions selected for the next commit. A commit saves a snapshot locally. A branch name such as `main` points to a commit. A remote name such as `origin` refers to a repository URL.

```mermaid
flowchart LR
    W[Working tree] -->|git add| I[Staging area]
    I -->|git commit| L[Local history]
    L -->|git push| H[GitHub repository]
```

Use `git status --short` to see changes, `git diff` to see unstaged edits, `git diff --cached` to review the next snapshot, and `git show --stat HEAD` to inspect the latest commit. A failed push leaves the local commit intact.

### 5. Test the startup contract

```bash
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m pip check
```

The [test](tests/test_startup.py) uses only standard library modules. `unittest` discovers test methods and reports failed assertions. `subprocess.run` launches a child process. `sys.executable` selects the current interpreter, and `Path` locates the repository root. The test checks the exit code, the printed line and the absence of errors. `pip check` checks installed package requirements. It cannot verify application behaviour.

**One exercise** · Change the greeting to include your first name, predict which assertion will fail, and run the test. Read the difference between the expected and actual strings. Update the expected string to match, rerun, and explain the result. Restore the original two strings by hand if you want to keep the original greeting. Record your observation in the checkpoint.

**Common mistakes and fixes**

| Symptom | What to check |
| --- | --- |
| Python reports `No module named documind` | Run from the folder containing both `documind/` and `pyproject.toml`. Check the interpreter path. |
| The terminal uses global packages | Check `sys.prefix` and run the command with the explicit virtual environment path. |
| A local commit is missing on GitHub | Inspect `git remote -v` and `git ls-remote origin HEAD`. An empty repository can return no references successfully. A missing or inaccessible repository returns an error. |
| Private files appear in a diff | Stop before committing. Ignore rules do not automatically untrack existing files. Inspect the staged paths and resolve the exposure first. |

### 6. Interview practice

**Five conceptual questions**

1. What information does retrieval add to a language model's input?
2. When would searching for an exact term be useful alongside searching by meaning?
3. Why might a citation point to a real document yet fail to support a claim?
4. How can two projects use different versions of the same Python library?
5. What changes locally when you commit, and what changes remotely when you push?

**Two practical questions**

1. Starting at the repository root, how would you recreate the environment, verify the interpreter and run the tests?
2. How would you check which files would enter the next Git commit and confirm that a local secret is ignored?

**One debugging question**

1. The startup command worked yesterday. Today it says `No module named documind`. Which two checks would you run first, and what would each result tell you?

**One design question**

1. Why did we choose a small package with a standard library startup test for the first milestone?

### 7. Revision and stopping point

Explain the Docker example aloud, draw the two search paths from memory, and describe the difference between a working tree, a commit and a push. Compare your answers with the walkthrough. The [checkpoint](PROGRESS.md) tracks implementation and practice separately.

## Day 02 · Reference for later review

The [configuration loader](documind/config.py) uses Pydantic Settings for environment overrides. [Document models](documind/models.py) use Pydantic v2 to validate metadata without reading files. [Startup](documind/__main__.py) handles [configuration errors](documind/exceptions.py) and separates the success message from diagnostic logs.

For the later project review, compare [settings precedence](tests/test_config.py), [metadata checks](tests/test_models.py) and [command behaviour](tests/test_startup.py). The [README](README.md#configuration) lists the settings and commands. No learning assessment was performed.

## Day 03 · Reference for later review

Start with the [two sample requests](README.md#api-v1) and follow them through the [FastAPI routes](documind/api.py). Compare the shared [metadata model](documind/models.py) with the [HTTP tests](tests/test_api.py). The API returns normalized metadata on success and field-level errors on failure. No file upload or database is involved.

## Day 04 · Remembering a document

Imagine a library catalogue. A catalogue entry tells you which book you found. You still need the book to read a page. Today DocuMind stores the catalogue entry, with an ID, filename and size. Later it will use that ID to link passages and citations back to a document.

Follow the [restart example](README.md#save-a-record-and-check-persistence) through the [metadata routes](documind/documents.py) and [database table](documind/database.py). SQLAlchemy translates Python operations into SQL. PostgreSQL saves the rows. Alembic records the [table definition](migrations/versions/0001_create_documents.py) so a new installation can build the same table.

## Day 05 · Uploading a source

Follow the [upload example](README.md#upload-a-document) through [file validation](documind/parsing.py), [PDF extraction](documind/pdf_reader.py) and [storage](documind/uploads.py). The document ID connects a file to its pages and passages. The SHA-256 hash identifies identical bytes even if someone renames the file. All rows are saved together, so a duplicate leaves no extra record.

## Day 06 · Passage boundaries

Use the [two-page example](examples/pages.json) and compare [fixed and heading-aware splitting](documind/chunking.py). Each passage has a page number and offsets into that cleaned page. The [storage routes](documind/chunks.py) keep the order and link each saved passage to its parent document. A blank page produces no passage but still counts toward the next page number.

## Day 07 · Finding similar meanings

In the [search demo](README.md#semantic-search), “stopped containers” matches a passage about containers that “have exited”. [MiniLM](documind/embeddings.py) turns each text into a vector of 384 numbers. [Search](documind/semantic.py) ranks the passages by how closely their vectors point in the same direction as the question's vector. The [tests](tests/test_embeddings.py) check that processing several texts together preserves their individual results.
