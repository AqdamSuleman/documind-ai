# DocuMind AI roadmap

Each checkbox represents verified implementation. [Progress](PROGRESS.md) records the evidence and the learner’s assessment separately. Complete one numbered step per session and wait for `NEXT DAY` before starting another.

## Implementation checklist

- [x] Day 01 · Project Foundation
- [x] Day 02 · Production Python and Configuration
- [x] Day 03 · FastAPI Backend
- [x] Day 04 · PostgreSQL Database
- [x] Day 05 · Document Upload and Parsing
- [x] Day 06 · Document Cleaning and Chunking
- [x] Day 07 · Embeddings and Semantic Similarity
- [ ] Day 08 · Vector Database Integration
- [ ] Day 09 · Keyword Search Using BM25
- [ ] Day 10 · Hybrid Search
- [ ] Day 11 · Cross-Encoder Reranking
- [ ] Day 12 · LLM Integration
- [ ] Day 13 · Complete RAG Pipeline
- [ ] Day 14 · Citations and Hallucination Control
- [ ] Day 15 · Streaming and Conversation Management
- [ ] Day 16 · Automated Evaluation
- [ ] Day 17 · Observability and Performance
- [ ] Day 18 · Professional Frontend
- [ ] Day 19 · Analytics, Testing and Containerisation
- [ ] Day 20 · Deployment and Portfolio Preparation

## Dataset and technology choices

Begin with small local examples when document work starts. Expand to appropriately licensed Docker, Kubernetes, Python, FastAPI or PostgreSQL documentation. Record the source, version and licence. Keep private files out of Git.

Implement retrieval directly in Python. The API uses FastAPI with Pydantic v2, PostgreSQL, SQLAlchemy and Alembic. Day 05 uses python-multipart for uploads and PyMuPDF for PDF extraction. Day 07 uses the Sentence Transformers model `all-MiniLM-L6-v2` with ONNX Runtime on the CPU. Future candidates include pgvector, `cross-encoder/ms-marco-MiniLM-L-6-v2` and a local Ollama model if hardware permits. Recheck hardware and model licences at the relevant step. Add pytest and other dependencies only when needed. The planned interface uses React, Vite, TypeScript and Tailwind CSS.

## Day 01 · Project Foundation

Run a small Python package in an isolated environment and record the learning plan in Git.

**Study topics**

What RAG is · Architecture of our application · Python virtual environments · Dependency management · Professional repository structure · Git basics

**Implementation**

- Project repository structure
- Python environment
- pyproject.toml
- .gitignore
- .env.example
- Initial README
- PROGRESS.md
- LEARNING.md
- ROADMAP.md
- AGENTS.md
- Minimal Python entry point

**Acceptance criteria**

- Environment works.
- Application entry point runs.
- Repository is organised.
- All 20 steps are documented.
- No future features are implemented.

## Day 02 · Production Python and Configuration

Load configuration predictably and validate document metadata before it reaches the rest of the application.

**Study topics**

Functions · Classes and objects · Type hints · Pydantic validation · Environment variables · Exception handling · Logging

**Implementation**

- Application configuration
- Document data models
- Custom exceptions
- Basic logging system

**Acceptance criteria**

- Valid configuration loads.
- Invalid inputs produce understandable errors.
- Basic unit tests pass.

## Day 03 · FastAPI Backend

Expose a versioned HTTP API that clients can inspect and call.

**Study topics**

HTTP and REST · GET and POST requests · Request and response models · Status codes · API validation · Swagger documentation

**Implementation**

- FastAPI application
- Health endpoint
- API versioning
- Basic request validation
- API tests

**Acceptance criteria**

- Server runs locally.
- Swagger documentation opens.
- Health endpoint and validation tests pass.

## Day 04 · PostgreSQL Database

Persist document metadata and track schema changes with migrations.

**Study topics**

Relational databases · Primary and foreign keys · ORM · Database sessions · Migrations

**Implementation**

- PostgreSQL using Docker Compose
- SQLAlchemy connection
- Document metadata table
- Alembic migrations
- Basic CRUD operations

**Acceptance criteria**

- Database connection works.
- Migrations run.
- Records can be created and retrieved.
- Data survives container restart.

## Day 05 · Document Upload and Parsing

Accept supported files safely and keep a link from extracted text back to its source.

**Study topics**

Multipart file upload · File validation · PDF extraction · Metadata preservation

**Implementation**

- PDF, TXT and Markdown upload endpoint
- File size and type validation
- Safe file storage
- Page-aware text extraction
- Document listing and deletion
- Duplicate detection through content hashes

**Acceptance criteria**

- Valid documents process successfully.
- Invalid and oversized documents are rejected.
- Source and page metadata are preserved.

## Day 06 · Document Cleaning and Chunking

Turn extracted text into searchable passages without losing their order or provenance.

**Study topics**

Why LLMs need chunking · Context limits · Chunk size · Chunk overlap · Document-aware splitting

**Implementation**

- Text cleaning
- Fixed-size chunking
- Recursive or heading-aware chunking
- Chunk metadata
- Chunk persistence

**Acceptance criteria**

- Documents split into meaningful chunks.
- Chunk order and source information remain intact.
- Different chunking strategies can be compared.

## Day 07 · Embeddings and Semantic Similarity

Represent passages as vectors and measure how closely two pieces of text match in meaning.

**Study topics**

Vectors · Embeddings · Dense representations · Cosine similarity · Embedding dimensions

**Implementation**

- Local embedding service
- Batch embedding generation
- Similarity calculation
- Small semantic search demonstration

**Acceptance criteria**

- Embeddings generate successfully.
- Related sentences can be compared.
- Model dimensions are verified.

## Day 08 · Vector Database Integration

Retrieve the closest stored passages directly from PostgreSQL.

**Study topics**

Vector databases · pgvector · Vector indexing · Exact and approximate nearest-neighbour search · HNSW fundamentals

**Implementation**

- Enable pgvector
- Store document embeddings
- Implement vector similarity queries
- Add configurable top-k retrieval
- Add an appropriate index when useful

**Acceptance criteria**

- Vectors persist in PostgreSQL.
- A query retrieves relevant chunks with similarity scores.
- Results include document metadata.

## Day 09 · Keyword Search Using BM25

Find literal terms, including flags, error codes and technical identifiers.

**Study topics**

Inverted indexes · Term frequency · Inverse document frequency · BM25 scoring · Limitations of semantic search

**Implementation**

- BM25 indexing
- Keyword retrieval
- Index rebuilding after document changes
- Comparison with vector search

**Acceptance criteria**

- Exact technical terms can be retrieved.
- Keyword and vector results are independently visible.
- Deleted documents are excluded from results.

## Day 10 · Hybrid Search

Fuse keyword and semantic rankings into one reproducible candidate list.

**Study topics**

Hybrid retrieval · Rank fusion · Reciprocal Rank Fusion · Ranking versus raw similarity scores

**Implementation**

- Combine BM25 and vector results
- Implement RRF manually
- Remove duplicate chunks
- Expose retrieval mode selection

**Acceptance criteria**

- Users can choose keyword, vector or hybrid retrieval.
- Fused rankings are reproducible.
- Ranking logic has unit tests.

## Day 11 · Cross-Encoder Reranking

Rescore promising passages with a model that reads each question and passage together.

**Study topics**

Bi-encoder versus cross-encoder · Candidate retrieval · Relevance scoring · Accuracy and latency trade-offs

**Implementation**

- Cross-encoder service
- Rerank top candidate passages
- Configurable retrieval and reranking limits
- Before-and-after comparison

**Acceptance criteria**

- Reranking works on retrieved passages.
- Scores and execution times are recorded.
- Reranking can be disabled.

## Day 12 · LLM Integration

Generate a response with a configurable model and handle provider failures.

**Study topics**

Tokens · Context windows · Temperature · Local versus hosted models · Model inference · Prompt structure

**Implementation**

- Local Ollama integration where hardware permits
- Configurable model provider
- Basic generation endpoint
- Timeouts and error handling
- Mock provider for automated testing

**Acceptance criteria**

- A configured real model generates a response.
- Provider failures are handled gracefully.
- Mock results are clearly distinguished from real inference.

## Day 13 · Complete RAG Pipeline

Answer a question using retrieved passages within the model’s context limit.

**Study topics**

Retrieval-augmented generation · Context construction · Prompt engineering · Context budgeting · Grounded generation

**Implementation**

- User question to retrieval pipeline
- Hybrid search
- Reranking
- Context assembly
- LLM response generation
- Complete question-answer endpoint

**Acceptance criteria**

- A user can ask questions about uploaded documents.
- Answers use retrieved context.
- Context stays within the selected model's limits.

## Day 14 · Citations and Hallucination Control

Make claims traceable to retrieved evidence and decline unsupported questions.

**Study topics**

Grounded answers · Source attribution · Evidence validation · Abstention · Prompt injection risks

**Implementation**

- Inline source citations
- Document and page references where available
- Expandable supporting passages
- Citation ID validation
- Insufficient-evidence response
- Treat retrieved documents as untrusted data

**Acceptance criteria**

- Citations resolve to actual retrieved passages.
- Unsupported questions can receive an honest fallback.
- Test documents containing misleading instructions are handled.

## Day 15 · Streaming and Conversation Management

Show partial answers as they arrive and keep each conversation’s history private.

**Study topics**

Async programming · Streaming responses · Server-Sent Events · Conversation history · Context management

**Implementation**

- Streaming chat endpoint
- Conversation sessions
- Bounded chat history
- Follow-up question handling
- Session isolation
- Clear conversation history

**Acceptance criteria**

- Responses stream incrementally.
- Separate sessions remain isolated.
- Follow-up questions use appropriate context.

## Day 16 · Automated Evaluation

Compare retrieval strategies and answer quality on reviewed examples.

**Study topics**

Golden datasets · Recall@K · Precision@K · MRR · Faithfulness · Answer relevance · Citation correctness

**Implementation**

- Evaluation dataset containing 50 reviewed test cases
- Include normal, ambiguous, unsupported and adversarial examples
- Deterministic retrieval evaluation scripts
- Answer evaluation using RAGAS or a suitable alternative
- Comparison of keyword, vector, hybrid and reranked retrieval

**Acceptance criteria**

- Evaluation is reproducible.
- Ground-truth source relevance is documented.
- Actual results are saved in JSON or CSV.
- Unavailable metrics are clearly marked.
- No fabricated results.

Collect candidate questions alongside sample passages in earlier sessions. Review them before using them as test cases.

## Day 17 · Observability and Performance

Measure where time and tokens go under documented test conditions.

**Study topics**

Latency · Time to first token · Percentiles · Application tracing · Token economics · Caching

**Implementation**

- Retrieval timing
- Reranking timing
- Generation timing
- End-to-end latency
- P50 and P95 measurements
- Token usage reporting where available
- Estimated API costs where applicable
- Structured logs without sensitive document contents
- Basic performance analytics endpoint

**Acceptance criteria**

- Pipeline bottlenecks can be identified.
- Benchmarks include hardware and test conditions.
- Performance claims are supported by measurements.

## Day 18 · Professional Frontend

Let a user upload documents, ask questions and inspect the evidence in a browser.

**Study topics**

Frontend and backend communication · React components · API integration · Streaming UI · Application state

**Implementation**

- Responsive React frontend
- Document management sidebar
- Upload interface
- AI chat interface
- Markdown and code rendering
- Clickable citations
- Source preview
- Retrieval settings
- Loading and error states

**Interface requirements**

- Professional AI SaaS appearance
- Clean typography
- Consistent spacing
- Thoughtful dark and light themes
- Accessible contrast
- Responsive mobile layout
- Minimal unnecessary animations
- No fake statistics or decorative dummy features

Prioritise working functionality over visual extras.

**Acceptance criteria**

- Users can upload, question and inspect sources from the UI.
- Every visible primary control works.

## Day 19 · Analytics, Testing and Containerisation

Run and test the application as a set of containers and display measured analytics.

**Study topics**

Integration testing · Docker networking · Docker Compose · CI pipelines · Production configuration

**Implementation**

- Simple analytics view using measured results
- Backend and frontend Dockerfiles
- Docker Compose integration
- Database persistence
- End-to-end smoke tests
- GitHub Actions for reliable automated checks
- Dependency and configuration review

**Acceptance criteria**

- Application starts through documented commands.
- Core tests pass.
- No credentials are committed.
- Persistent data survives normal restarts.

## Day 20 · Deployment and Portfolio Preparation

Give another developer a reproducible demo and prepare evidence-backed portfolio material.

**Study topics**

Deployment architecture · Production limitations · Technical documentation · Explaining system design in interviews

**Implementation**

- Final integration testing
- Deployment-ready configuration
- Local reproducible demo
- Optional live deployment if explicitly authorised
- Professional GitHub README
- Mermaid architecture diagrams
- Setup instructions
- API documentation
- Screenshots from the actual application
- Real evaluation results
- Real latency benchmarks
- Retrieval strategy comparison
- Known limitations
- Future improvements
- Demo video script
- Resume bullet points
- Technical interview preparation document

**Acceptance criteria**

- Another developer can reproduce the project.
- Every portfolio claim is supported by evidence.
- Incomplete features are honestly documented.
- The final application demonstrates the complete RAG pipeline.
