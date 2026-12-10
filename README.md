# Media Arts Interpretation Platform

An online platform to ingest heterogeneous artwork documentation from an Excel file,
structure it into a typed dataset, visualise it as a **knowledge graph**
(NetworkX for computation + Neo4j for persistence), **embed and retrieve** all
information with **Qdrant**, and read each artwork through up to **10 fixed
interpretive "lenses"** (skill pages).

> Status: early scaffold. Stage 1 (schema + Excel ingestion) in progress.

## Why this exists

Born-digital and time-based media art needs documentation that captures not just
"who/what/when" but versions, migration history, provenance, rights, and the
statements (artist / curatorial) that frame it. This platform turns a spreadsheet
of such records into a navigable graph plus semantic search plus multiple
interpretive readings.

## Architecture

| Component | Tech | Role |
|---|---|---|
| Backend API | FastAPI | Upload, ingest, graph & search endpoints, lens rendering |
| Ingestion | pandas + openpyxl + Pydantic | Excel → validated, normalized entities & relationships; media download |
| Graph (compute/viz) | NetworkX | Layout, metrics, subgraph selection, viz export |
| Graph (persistent) | Neo4j | Durable store + Cypher queries |
| Embeddings + retrieval | OpenAI embeddings + Qdrant | Vectorise text/statements/media; semantic search + related |
| Lens engine | OpenAI chat + templates | 10 fixed perspectives → skill pages per artwork |
| Frontend | React + Vite + Cytoscape.js | Upload, interactive graph, search, lens pages |

## Data model

Entities: `Artwork`, `Person` (role on edge: artist / collaborator / technician /
designer / curator), `Institution`/`Collection`, `Statement` (artist /
curatorial-producer), `Version` / `Edition` / `MigrationEvent`, `Rights`, `Media`
(document / video / audio).

Core artwork fields: title, short factual description, creation date or date range,
country/place of production, version, edition, current owner/holding institution,
rights holder + permitted uses, artist & curatorial statements.

## Status — all stages implemented

1. ✅ **Schema + Excel ingestion** — canonical `Artwork` model; column-mapped ingestion.
2. ✅ **Catalogue harvest** — Fundación Telefónica OPAC (1,171 records) + the full
   **VIDA Art & Artificial Life** corpus (151 works, editions 3–16) from the web,
   enriched and mapped to the full per-artwork documentation schema.
3. ✅ **Knowledge graph** — NetworkX (compute/viz) + optional Neo4j sync.
4. ✅ **Embeddings + retrieval** — OpenAI embeddings + Qdrant, with a local
   fake-embedder + in-memory store fallback (no keys/services needed).
5. ✅ **Lens engine** — 10 editable interpretive lenses → per-artwork "skill pages".
6. ✅ **FastAPI backend + React/Cytoscape frontend + Docker Compose**.

## Run it

**Local (no external services, no API key — uses the fake providers):**

```bash
# backend
cd backend && uv venv --python 3.11 && uv pip install -e ".[dev]"
.venv/bin/uvicorn app.platform.api:app --reload      # http://localhost:8000

# frontend (separate shell)
cd frontend && npm install && npm run dev             # http://localhost:5173
```

**Full stack with Neo4j + Qdrant + OpenAI:**

```bash
cp .env.example .env            # set OPENAI_API_KEY, AI_PROVIDER=openai
docker compose up --build       # frontend :5173, backend :8000, neo4j :7474, qdrant :6333
```

The harvest/catalogue pipeline lives in `backend/app/harvester/` (see its README);
the platform (graph, embeddings, lenses, API) in `backend/app/platform/`.

## Configuration

Copy `.env.example` to `.env` and fill in values. **Never commit `.env`.**
The `OPENAI_API_KEY` is read from the environment only.

## Development

See `backend/README.md` (added in stage 1).
