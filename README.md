# Sanatma — Indian Scriptures Guide

Semantic Q&A over Indian scriptures — including **indirect life questions** (stress, conflict, duty, low mood) answered with Gita-based wisdom, citations, and relatable examples — plus bilingual (Hindi/English) support, verse lookup, and Sanskrit on request.

**Stack:** Pinecone · S3/MinIO · PostgreSQL · multilingual-e5-small · Cerebras · LangGraph · FastAPI · Next.js

---

## Architecture

| Layer | Local (Docker) | Production (swap `.env` only) |
|-------|----------------|-------------------------------|
| **Chunk storage** | MinIO (`S3_ENDPOINT_URL`) | AWS S3 |
| **Chunk registry + chat history** | PostgreSQL Docker | AWS RDS |
| **Embeddings + metadata** | Pinecone Cloud (1 index, 5 namespaces) | Same |

**Data source:** `finalized_data/` only  
**Namespaces:** `bhagavad-gita`, `vedas`, `upnishads`, `puranas`, `ayurveda`  
**Retrieval:** Semantic search (Pinecone) + S3 hydration via Postgres registry

---

## Quick Start

### 1. Python environment & dependencies

```bash
uv venv
uv pip install -e . -r requirements.txt
```

### 2. Start local infrastructure

```bash
docker compose up -d
```

### 3. Configure environment variables

```bash
cp .env.example .env
# Fill in: PINECONE_API_KEY, CEREBRAS_API_KEY
# S3/MinIO defaults work with docker compose out of the box
```

### 4. Ingest knowledge base (run once)

```bash
uv run python -m ingestion.setup_s3
uv run python -m ingestion.setup_pinecone --recreate
uv run python -m ingestion.ingest --dry-run          # validate chunk counts
uv run python -m ingestion.ingest                    # all 5 scriptures
# Or one at a time:
uv run python -m ingestion.ingest --scripture bhagavad-gita
```

PostgreSQL schema (conversations + chunks registry) is applied automatically on FastAPI startup.

---

## Running the Application

```bash
# Terminal 1: FastAPI backend (port 8000)
# Use --host 0.0.0.0 if you need direct LAN access to the API (optional for normal dev).
uv run uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2: Next.js frontend (port 3000)
cd frontend && npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

**Other laptops / phones on the same Wi‑Fi:** open `http://<this-pc-ip>:3000` (for example `http://192.168.0.132:3000`). Chat streaming is proxied through Next.js, so those devices only need **port 3000** allowed through the firewall on the dev PC—not port 8000.

**Frontend env (optional):** in `frontend/.env.local`, set `API_INTERNAL_URL=http://127.0.0.1:8000` if FastAPI is on the same machine (default). Point it at another host only if the API is not local. You no longer need `NEXT_PUBLIC_API_URL` for chat streaming.

---

## Project Structure

```
Sanatma-Chatbot/
├── src/                          Python application (src layout)
│   ├── api/                      FastAPI backend
│   │   ├── main.py               App entrypoint + CORS + startup
│   │   ├── schemas.py            Pydantic request/response models
│   │   ├── routes/               chat (SSE), history CRUD
│   │   └── db/                   asyncpg pool, models, init.sql
│   ├── config/                   settings, constants, paths
│   ├── core/                     embeddings, LLM, prompts, router
│   ├── ingestion/                S3 + Postgres + Pinecone ingestion
│   ├── retrieval/                Semantic Pinecone retriever + LangGraph
│   ├── storage/                  S3 client (MinIO / AWS)
│   ├── scripts/                  chunk schema helpers
│   └── utils/                    Query parsing
├── frontend/                     Next.js 14 + TypeScript + Tailwind
├── finalized_data/               Knowledge-base source files
├── docker-compose.yml            Postgres + MinIO (local dev)
├── pyproject.toml                Editable package config (src layout)
└── requirements.txt
```

## Adding / Updating Scriptures

1. Add source under `finalized_data/<scripture>/`
2. Register in `src/config/constants.py` (`SCRIPTURES` dict)
3. Re-ingest: `uv run python -m ingestion.ingest --scripture <slug>`
4. Add namespace to `PINECONE_READY_NAMESPACES` in `.env` if new
