# Platform layer

Turns the harvested catalogue into an interactive interpretation platform.

| Module | Role |
|---|---|
| `dataset.py` | Loads the harvested corpus (VIDA + Telefónica) into canonical `Artwork` objects. |
| `graph.py` | Builds the knowledge graph in **NetworkX** (nodes: Artwork, Person, Institution, Statement, Version, Rights, Tag, Country, Edition); optional **Neo4j** sync. Provides subgraphs, shared-connection discovery, and vis-JSON export. |
| `embeddings.py` | Chunks each artwork and embeds it. Embeddings: **OpenAI** (`text-embedding-3-small`) or a deterministic **fake** embedder. Vector store: **Qdrant** or an in-memory cosine store. Semantic search over the whole catalogue. |
| `lenses.yaml` | The **10 interpretive lenses** (perspectives), fully editable. |
| `lens_engine.py` | For an artwork × lens, assembles graph focus + related works + prompt and asks an LLM (**OpenAI** chat or a **fake** offline draft) to produce the "skill page" reading. |
| `api.py` | FastAPI app exposing artworks, graph, search, lenses, and lens pages; plus Excel upload to rebuild the dataset. |

## Providers (env)

- `AI_PROVIDER=fake` (default) → no API key, runs fully offline for dev/tests.
- `AI_PROVIDER=openai` + `OPENAI_API_KEY` → real embeddings and lens readings.
- `QDRANT_ENABLED=true` + `QDRANT_URL` → use Qdrant; otherwise in-memory.
- `NEO4J_ENABLED=true` + `NEO4J_URI/USER/PASSWORD` → mirror the graph into Neo4j.

## Run

```bash
uvicorn app.platform.api:app --reload
# try:
#   GET /api/health
#   GET /api/artworks
#   GET /api/search?q=robots artificial life
#   GET /api/artworks/<id>/lenses
```

## The 10 lenses

Conservation & Migration · Provenance & Ownership · Material & Technical ·
Authorship & Collaboration · Rights & Access · Art-historical Context ·
Curatorial Framing · Phenomenological / Viewer · Institutional / Network ·
Ecological / Biopolitical.

Edit `lenses.yaml` to add/replace any lens — each is declarative (name,
description, `graph_focus`, `retrieval_query`, `prompt`).
