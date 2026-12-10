# Media Art Knowledge Graph Platform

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

## Staged build plan

1. **Repo skeleton + schema + Excel ingestion** → structured dataset (no external services, verifiable with a sample file). ← current
2. NetworkX graph + visualisation export.
3. Neo4j sync.
4. Embeddings + Qdrant retrieval.
5. Lens engine + skill pages.
6. Docker Compose deployment + docs.

## Configuration

Copy `.env.example` to `.env` and fill in values. **Never commit `.env`.**
The `OPENAI_API_KEY` is read from the environment only.

## Development

See `backend/README.md` (added in stage 1).
