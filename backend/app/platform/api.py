"""FastAPI backend for the media-art interpretation platform.

Endpoints:
  GET  /api/health
  POST /api/upload                 upload an Excel to (re)build the dataset
  GET  /api/artworks               list artworks (id, title, artist, date, country)
  GET  /api/artworks/{id}          one artwork (full canonical record)
  GET  /api/graph                  full knowledge graph (vis json)
  GET  /api/artworks/{id}/graph    ego subgraph for one artwork
  GET  /api/search?q=...           semantic retrieval
  GET  /api/lenses                 the 10 lenses (metadata)
  GET  /api/artworks/{id}/lenses   all lens pages for an artwork
  GET  /api/artworks/{id}/lenses/{lens_id}   one lens page

Builds the dataset/graph/index lazily at startup from the harvested corpus; an
upload rebuilds them from the posted Excel.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from contextlib import asynccontextmanager

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.ingestion import ExcelIngestor
from app.models import Dataset
from app.platform.dataset import load_dataset
from app.platform.embeddings import RetrievalIndex
from app.platform.graph import KnowledgeGraph, build_graph
from app.platform.lens_engine import LensEngine, load_lenses

class State:
    dataset: Dataset
    kg: KnowledgeGraph
    index: RetrievalIndex
    engine: LensEngine
    by_id: dict


S = State()


def _rebuild(dataset: Dataset) -> None:
    S.dataset = dataset
    S.kg = build_graph(dataset)
    S.index = RetrievalIndex().build(dataset)
    S.engine = LensEngine(S.kg, S.index)
    S.by_id = {a.id: a for a in dataset.artworks}


@asynccontextmanager
async def lifespan(app: FastAPI):
    _rebuild(load_dataset())
    yield


app = FastAPI(title="Media Arts Interpretation Platform", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "artworks": len(S.dataset.artworks),
            "graph_nodes": S.kg.g.number_of_nodes(),
            "lenses": len(S.engine.lenses)}


@app.post("/api/upload")
async def upload(file: UploadFile = File(...)) -> dict:
    suffix = Path(file.filename or "upload.xlsx").suffix or ".xlsx"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name
    try:
        ds = ExcelIngestor().ingest_excel(tmp_path)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(400, f"Could not ingest Excel: {e}") from e
    _rebuild(ds)
    return {"ingested": len(ds.artworks), "report": ds.ingestion_report()}


@app.get("/api/artworks")
def list_artworks() -> list[dict]:
    out = []
    for a in S.dataset.artworks:
        artists = ", ".join(p.name for p in a.people if p.role.value == "artist")
        out.append({
            "id": a.id, "title": a.title, "artist": artists,
            "date": a.creation_date.raw if a.creation_date else None,
            "country": a.country, "version": a.version,
            "technique": a.extra.get("technique_tags", ""),
            "missing": a.missing_fields(),
        })
    return out


@app.get("/api/artworks/{artwork_id}")
def get_artwork(artwork_id: str) -> dict:
    art = S.by_id.get(artwork_id)
    if not art:
        raise HTTPException(404, "artwork not found")
    return art.model_dump(mode="json")


@app.get("/api/graph")
def full_graph() -> dict:
    return S.kg.to_vis_json()


@app.get("/api/artworks/{artwork_id}/graph")
def artwork_graph(artwork_id: str, radius: int = 1) -> dict:
    if artwork_id not in S.by_id:
        raise HTTPException(404, "artwork not found")
    return S.kg.to_vis_json(S.kg.subgraph_for_artwork(artwork_id, radius=radius))


@app.get("/api/search")
def search(q: str, top_k: int = 10) -> dict:
    hits = S.index.search(q, top_k=top_k)
    results = []
    seen = set()
    for h in hits:
        art = S.by_id.get(h.artwork_id)
        key = h.artwork_id
        results.append({
            "artwork_id": h.artwork_id,
            "title": art.title if art else h.artwork_id,
            "kind": h.kind, "score": round(h.score, 4), "text": h.text[:160],
            "new_artwork": key not in seen,
        })
        seen.add(key)
    return {"query": q, "results": results}


@app.get("/api/lenses")
def lenses() -> list[dict]:
    return [{"id": l.id, "name": l.name, "description": l.description}
            for l in S.engine.lenses]


@app.get("/api/artworks/{artwork_id}/lenses")
def all_lens_pages(artwork_id: str) -> dict:
    art = S.by_id.get(artwork_id)
    if not art:
        raise HTTPException(404, "artwork not found")
    pages = S.engine.render_all(art)
    return {"artwork_id": artwork_id, "title": art.title,
            "pages": [p.__dict__ for p in pages]}


@app.get("/api/artworks/{artwork_id}/lenses/{lens_id}")
def one_lens_page(artwork_id: str, lens_id: str) -> JSONResponse:
    art = S.by_id.get(artwork_id)
    if not art:
        raise HTTPException(404, "artwork not found")
    lens = next((l for l in S.engine.lenses if l.id == lens_id), None)
    if not lens:
        raise HTTPException(404, "lens not found")
    return JSONResponse(S.engine.render(art, lens).__dict__)


# --- serve the built frontend (single-service deploy) --------------------
# If the frontend has been built into backend/app/platform/static (done by the
# Docker build / Render build command), serve it as a SPA so the whole app is
# reachable from one URL. API routes above take precedence.
_STATIC_DIR = Path(__file__).parent / "static"
if _STATIC_DIR.exists():
    from fastapi.staticfiles import StaticFiles
    from fastapi.responses import FileResponse

    app.mount("/assets", StaticFiles(directory=_STATIC_DIR / "assets"), name="assets")

    @app.get("/{full_path:path}")
    def spa(full_path: str):
        # Let unknown non-API paths fall back to index.html (client routing).
        candidate = _STATIC_DIR / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(_STATIC_DIR / "index.html")
