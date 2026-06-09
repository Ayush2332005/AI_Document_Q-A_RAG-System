# AI Document Q&A System (RAG)

A **production-ready** Retrieval-Augmented Generation (RAG) API built with FastAPI.  
Upload PDF, DOCX, or TXT files — then ask natural-language questions and receive grounded answers with source citations.

---

## Table of Contents
1. [Features](#features)
2. [Architecture](#architecture)
3. [Tech Stack](#tech-stack)
4. [Folder Structure](#folder-structure)
5. [Quick Start](#quick-start)
6. [Docker Deployment](#docker-deployment)
7. [API Reference](#api-reference)
8. [Configuration](#configuration)
9. [RAG Pipeline](#rag-pipeline)
10. [Testing](#testing)
11. [Git Commit Guide](#git-commit-guide)

---

## Features

| Module | Capability |
|--------|-----------|
| **Auth** | JWT register/login, bcrypt passwords, role-based access |
| **Documents** | Upload PDF/DOCX/TXT, text extraction, chunking, embedding |
| **Vector Search** | FAISS per-user index, cosine similarity, configurable top-K |
| **RAG** | Context-grounded LLM answers (HuggingFace / OpenAI / Anthropic) |
| **Citations** | Every answer cites document name, page number, similarity score |
| **Chat History** | Persistent Q&A log per user |
| **Security** | CORS, input validation, SQL injection protection via ORM |
| **Observability** | Structured JSON logging, request timing headers, /health endpoint |
| **Deployment** | Multi-stage Dockerfile, Docker Compose, Alembic migrations |

---

## Architecture

```
Request → FastAPI Router
               ↓
         Service Layer          ← Business logic
               ↓
       Repository Layer         ← DB queries (SQLAlchemy)
               ↓
         PostgreSQL             ← Metadata, chunks, history

Upload → Text Extraction → Chunking → Embedding → FAISS Index
                                                        ↓
Question → Query Embedding → FAISS Search → Top-K Chunks
                                                 ↓
                              Context Builder → LLM → Answer + Sources
```

**Clean Architecture layers:**
- `api/v1/` — HTTP routing, request/response serialisation
- `services/` — Orchestration, business rules
- `repositories/` — Data access, SQL queries
- `models/` — ORM (PostgreSQL schema)
- `schemas/` — Pydantic validation (API contract)
- `rag/` — Retrieval + generation pipeline
- `vector_store/` — FAISS index management

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Web Framework | FastAPI + Uvicorn |
| Database | PostgreSQL 16 + SQLAlchemy 2 (async) |
| Migrations | Alembic |
| Auth | JWT (python-jose) + bcrypt (passlib) |
| Embeddings | Sentence Transformers (all-MiniLM-L6-v2) |
| Vector Store | FAISS (faiss-cpu) |
| LLM | HuggingFace Transformers / OpenAI / Anthropic |
| PDF parsing | pdfplumber |
| DOCX parsing | python-docx |
| Deployment | Docker + Docker Compose |
| Testing | pytest + pytest-asyncio + httpx |

---

## Folder Structure

```
rag-system/
├── app/
│   ├── api/v1/
│   │   ├── auth/router.py       # POST /register, /login, GET /me
│   │   ├── documents/router.py  # POST /upload, GET /, /{id}, DELETE /{id}
│   │   ├── chat/router.py       # POST /ask, GET /history
│   │   └── deps.py              # JWT dependency injection
│   ├── core/
│   │   ├── config.py            # Pydantic BaseSettings (all env vars)
│   │   ├── security.py          # Password hashing + JWT
│   │   └── logging_config.py    # Structured JSON logging
│   ├── db/
│   │   ├── database.py          # Async engine + session factory
│   │   └── base.py              # DeclarativeBase + mixins
│   ├── models/                  # SQLAlchemy ORM models
│   ├── schemas/                 # Pydantic request/response schemas
│   ├── repositories/            # Async data access layer
│   ├── services/                # Business logic services
│   ├── vector_store/            # FAISS index manager
│   ├── rag/                     # Retriever, context builder, generator, pipeline
│   ├── utils/                   # File, text, validation helpers
│   └── main.py                  # App factory + lifespan hooks
├── alembic/                     # DB migration scripts
├── tests/
│   ├── unit/                    # Auth, text processing unit tests
│   ├── api/                     # HTTP endpoint integration tests
│   └── rag/                     # Retrieval and context builder tests
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── alembic.ini
├── pytest.ini
└── .env.example
```

---

## Quick Start

### Prerequisites
- Python 3.11+
- PostgreSQL 14+ running locally  
  OR use Docker (see below)

### 1. Clone and set up environment

```bash
git clone <your-repo>
cd rag-system

python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env with your settings:
#   DATABASE_URL, SECRET_KEY, LLM_PROVIDER, etc.
```

### 3. Create the database

```bash
# Create PostgreSQL database
createdb ragdb

# Run migrations
alembic upgrade head
```

### 4. Start the server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open **http://localhost:8000/docs** for the interactive Swagger UI.

---

## Docker Deployment

### One-command startup

```bash
cp .env.example .env
# Edit .env — at minimum set SECRET_KEY

docker-compose up --build
```

This starts:
- **PostgreSQL** on port 5432
- **FastAPI app** on port 8000 (auto-runs migrations on start)

### With pgAdmin (dev only)

```bash
docker-compose --profile dev up
# pgAdmin at http://localhost:5050  admin@rag.local / admin
```

### Production build

```bash
docker build -t rag-api:latest .
docker run -d \
  --env-file .env \
  -p 8000:8000 \
  -v uploads:/app/uploads \
  -v vectors:/app/vector_store_data \
  rag-api:latest
```

---

## API Reference

Full Swagger docs at `/docs` when running. Quick reference:

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Create account, returns JWT |
| POST | `/api/v1/auth/login` | Login, returns JWT |
| GET | `/api/v1/auth/me` | Current user profile |

### Documents

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/documents/upload` | Upload + process a file |
| GET | `/api/v1/documents` | List user's documents (paginated) |
| GET | `/api/v1/documents/{id}` | Get single document |
| DELETE | `/api/v1/documents/{id}` | Delete document + vectors + file |

### Chat / RAG

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/chat/ask` | Ask a question, get grounded answer |
| GET | `/api/v1/chat/history` | Paginated Q&A history |

### Example: Ask a question

```bash
curl -X POST http://localhost:8000/api/v1/chat/ask \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"question": "What is clustering?"}'
```

Response:
```json
{
  "question": "What is clustering?",
  "answer": "Clustering is the process of grouping similar data points together based on their features.",
  "sources": [
    {
      "chunk_id": "uuid...",
      "document_name": "DataMining.pdf",
      "page_number": 12,
      "chunk_index": 5,
      "similarity_score": 0.8923,
      "excerpt": "Clustering is the process of grouping similar..."
    }
  ],
  "chunks_retrieved": 3,
  "llm_model": "google/flan-t5-base"
}
```

---

## Configuration

All settings via environment variables (see `.env.example`).

| Variable | Default | Description |
|----------|---------|-------------|
| `SECRET_KEY` | random | JWT signing key (change in prod!) |
| `DATABASE_URL` | local postgres | PostgreSQL connection string |
| `LLM_PROVIDER` | `huggingface` | `huggingface` / `openai` / `anthropic` |
| `HF_MODEL_NAME` | `google/flan-t5-base` | HuggingFace model |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Sentence transformer model |
| `CHUNK_SIZE` | `500` | Characters per text chunk |
| `CHUNK_OVERLAP` | `50` | Overlap between chunks |
| `TOP_K_RESULTS` | `5` | Chunks retrieved per query |
| `MAX_FILE_SIZE_MB` | `50` | Upload size limit |

---

## RAG Pipeline

```
User Question
     │
     ▼
[1] Embed query         ← SentenceTransformer.encode()
     │
     ▼
[2] FAISS search        ← UserFAISSIndex.search(top_k=5)
     │
     ▼
[3] Load chunk metadata ← SELECT * FROM document_chunks WHERE id IN (...)
     │
     ▼
[4] Filter + rank       ← similarity_score >= threshold
     │
     ▼
[5] Build context       ← "[Source 1: doc.pdf, Page 3]\n chunk text..."
     │
     ▼
[6] Build prompt        ← System instructions + context + question
     │
     ▼
[7] LLM generate        ← HuggingFace / OpenAI / Anthropic
     │
     ▼
[8] Package citations   ← {document_name, page_number, score, excerpt}
     │
     ▼
[9] Save to chat_history ← PostgreSQL JSONB
     │
     ▼
AskResponse → user
```

---

## Testing

```bash
# Run all tests
pytest

# Run with coverage report
pytest --cov=app --cov-report=html
open htmlcov/index.html

# Run only unit tests (no DB needed)
pytest tests/unit/

# Run API tests
pytest tests/api/
```

---

## Git Commit Guide

```bash
# Step 1: Project setup
git init && git add . && git commit -m "feat: initial project structure and config"

# Step 2: Core infrastructure
git add app/core/ app/db/ && git commit -m "feat: async database engine and security utilities"

# Step 3: Models
git add app/models/ && git commit -m "feat: SQLAlchemy ORM models (user, document, chunk, chat)"

# Step 4: Auth module
git add app/schemas/ app/repositories/ app/services/auth.py app/api/v1/auth/ \
  && git commit -m "feat: JWT authentication (register, login, /me)"

# Step 5: Document module
git add app/services/text_processing.py app/services/document.py \
  app/api/v1/documents/ \
  && git commit -m "feat: document upload, extraction, and processing pipeline"

# Step 6: Embeddings + FAISS
git add app/services/embedding.py app/vector_store/ \
  && git commit -m "feat: sentence-transformer embeddings and FAISS vector store"

# Step 7: RAG pipeline
git add app/rag/ && git commit -m "feat: RAG pipeline with retriever, context builder, and LLM generator"

# Step 8: Chat module
git add app/api/v1/chat/ && git commit -m "feat: chat endpoints with Q&A history and source citations"

# Step 9: Tests
git add tests/ && git commit -m "test: unit and API tests for auth, documents, and RAG"

# Step 10: Docker
git add Dockerfile docker-compose.yml && git commit -m "chore: Docker and Docker Compose production deployment"
```
