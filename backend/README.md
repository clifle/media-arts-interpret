# Backend — Media Art Knowledge Graph

FastAPI backend for Excel ingestion, knowledge-graph construction (NetworkX +
Neo4j), embeddings/retrieval (Qdrant), and interpretive lens pages.

## Setup

```bash
uv venv --python 3.11
uv pip install -e ".[dev]"
```

Optional extras: `.[graph]` (Neo4j), `.[vectors]` (Qdrant), `.[ai]` (OpenAI).

## Run ingestion on a file

```bash
python -m app.cli ingest path/to/file.xlsx
```

## Test

```bash
pytest
```

## Layout

- `app/models.py` — canonical Pydantic data model (entities + relationships).
- `app/column_mapping.yaml` — declarative Excel-header → canonical-field mapping.
- `app/ingestion.py` — Excel → `Dataset`.
- `app/cli.py` — command-line ingestion + report.
