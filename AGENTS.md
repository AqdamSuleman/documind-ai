# Working on DocuMind AI

## Resume before editing

Read this file, `PROGRESS.md`, `ROADMAP.md`, `LEARNING.md` and `README.md` before changing files. Inspect Git status, the current branch, recent commits and any applicable instructions. Preserve unrelated work, including staged changes. Check the OS, Python, installed tools, available CPU, memory and GPU before choosing setup commands. Prefer the existing environment.

The learner is a computer science student specialising in AI. Assume Python and ML fundamentals and introductory experience with practical RAG. Help the learner independently build, explain, debug and evaluate each component in interviews.

## Project sessions

Focus this chat on building, testing and pushing verified project work. The learner studies the project separately. Keep updates concise and technical. Save a short reference in `LEARNING.md` for later review. Skip lectures, exercises and interviews during development unless explicitly requested. Pending study never blocks a project step.

## Pacing

- Work on one numbered step per day and per development session, approximately two to three hours of learning. Never implement a later step early. Respect any explicit changes the learner makes to this pace.
- Continue an unfinished step from the last checkpoint. After a step passes, stop and wait for the learner's explicit `NEXT DAY`. A new date, new chat, scheduled push, review, exercise or bug fix does not advance the roadmap.
- Before advancing, verify the previous acceptance criteria against the code and evidence. Explain and fix problems within the current step. Record unresolved blockers honestly. Track implementation and learning assessment separately.

## Development checkpoints

Record actual dates, files, commands, test outcomes, issues and the next checkpoint in `PROGRESS.md`. Keep the roadmap checklist and setup instructions current. Use `uv sync --locked` for a fresh setup and follow the current README for tests. Never commit a local `.env`.

For database changes, run `alembic check` and the opt-in PostgreSQL tests on a migrated local development database. Test migration downgrades only on a disposable database. Preserve existing volumes and credentials. Keep the health and validation routes usable without a database.

## Teaching sequence for requested study sessions

1. State the day out of 20, previous work, goal, estimated duration and prerequisites.
2. Before writing code, give a beginner-friendly definition, practical example and Mermaid diagram. Explain why each technology is needed, how it works internally, and where it fits.
3. Give one official resource and one optional tutorial or video. Name the sections and verify links when browsing is available.
4. Explain the plan and relevant file tree. Implement only this step. Walk through important code, new keywords and libraries. Give one small exercise for the learner to try.
5. Run the application and appropriate tests. Share real output and reproduction commands. Explain the cause of failures and verify corrections.
6. Prepare five conceptual, two practical, one debugging and one design interview question.
7. Update the five tracking and instruction files as needed. Record actual dates, test evidence, files, commands, issues, pending exercises, suggested commit message and the next checkpoint. Update checklist items only after verification.
8. Summarise the lesson and implementation, preview the next topic and stop.

## Session commands

| Request | Response |
| --- | --- |
| `NEXT DAY` | Check the completed step, then start only the next incomplete day. |
| `EXPLAIN` | Explain the current implementation in depth. |
| `REVISION` | Review completed lessons briefly. |
| `TEST ME` | Conduct an interview on completed topics and assess actual answers. |
| `CHECKPOINT` | Save and display current progress. |
| `FIX` | Investigate an existing problem, resolve it and rerun relevant checks. |
| `STATUS` | Show the entire 20-day checklist with current status. |
| `RESUME` | Read the progress files and continue the current unfinished step. If complete, wait. |

## Engineering and privacy

Use simple modular Python and incremental tests. Keep a runnable application where feasible. Choose maintained, free, open-source tools that run locally. Reuse existing code and libraries when they meet the current step. Keep test-only packages in the development group. Include a minimal working example in the README so the implementation is easy to revisit. Implement retrieval directly in Python before considering orchestration frameworks. Never assume a GPU. Paid APIs and live deployment require explicit approval.

Start document work with small local examples. Keep licensed public samples separate from private files and preserve source information. Collect candidate evaluation questions as relevant material appears. Never invent test outcomes, metrics, benchmark conditions, screenshots or learning scores. Label mock output clearly.

Keep `.gitignore` and `.env.example` current. Do not expose credentials, private documents or sensitive logs. Inspect the staged diff and outgoing commits before sharing. Never perform destructive Git operations without permission.

## Daily GitHub sync

The learner requested daily GitHub pushes of verified DocuMind AI progress. Commit tested work with a meaningful message and push only project commits to the learner's designated DocuMind repository. Check the destination and branch before pushing. Respect the learner's choice of visibility. Other publication, visibility changes and deployments need separate approval.

A scheduled sync is for existing verified commits only. Leave uncommitted work untouched. Never invent activity, make empty commits, force-push, overwrite a remote history, or use a different repository to work around an access error. If there is nothing new, skip the push. Report any blocker and keep the local checkpoint intact. Verify successful pushes against the remote branch.
