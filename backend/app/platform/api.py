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
from app.platform.critical_engine import CriticalEngine

class State:
    dataset: Dataset
    kg: KnowledgeGraph
    index: RetrievalIndex
    engine: CriticalEngine
    by_id: dict


S = State()


def _rebuild(dataset: Dataset) -> None:
    S.dataset = dataset
    S.kg = build_graph(dataset)
    S.index = RetrievalIndex().build(dataset)
    S.engine = CriticalEngine(S.kg, S.index)
    S.by_id = {a.id: a for a in dataset.artworks}


@asynccontextmanager
async def lifespan(app: FastAPI):
    _rebuild(load_dataset())
    yield


app = FastAPI(title="Media Arts Interpretation Platform", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)


# Optional site-wide password (HTTP Basic). Enabled only when SITE_PASSWORD is
# set (e.g. a Hugging Face Space secret). Username is "visitor" (or SITE_USER).
import base64 as _b64
import os as _os
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response


class _PasswordGate(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        pwd = _os.getenv("SITE_PASSWORD", "")
        if not pwd:
            return await call_next(request)
        if request.url.path == "/api/health":  # allow health checks unauthenticated
            return await call_next(request)
        user = _os.getenv("SITE_USER", "visitor")
        header = request.headers.get("authorization", "")
        if header.startswith("Basic "):
            try:
                decoded = _b64.b64decode(header[6:]).decode("utf-8")
                u, _, p = decoded.partition(":")
                if u == user and p == pwd:
                    return await call_next(request)
            except Exception:  # noqa: BLE001
                pass
        return Response(status_code=401,
                        headers={"WWW-Authenticate": 'Basic realm="Media Arts"'},
                        content="Authentication required.")


app.add_middleware(_PasswordGate)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "artworks": len(S.dataset.artworks),
            "graph_nodes": S.kg.g.number_of_nodes(),
            "patrimonio_objects": getattr(S.kg, "_pt_total", 0),
            "lenses": 1}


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
    return [{"id": "critical_reading", "name": "Critical reading",
             "description": "A single critical reading via a 3×3 matrix of perspectives "
             "(Holistic, Fetishistic, Dialectic) × methods (Circular, Symptomatic, "
             "Deconstructive), under anti-reductionist control skills."}]


@app.get("/api/artworks/{artwork_id}/critical-reading")
def critical_reading(artwork_id: str, cells: str | None = None) -> JSONResponse:
    """Full 'Critical reading' for an artwork. Optional ?cells=holistic_x_circular,..."""
    art = S.by_id.get(artwork_id)
    if not art:
        raise HTTPException(404, "artwork not found")
    chosen = cells.split(",") if cells else None
    cr = S.engine.render(art, cells=chosen)
    return JSONResponse({
        "artwork_id": cr.artwork_id, "artwork_title": cr.artwork_title,
        "perceptual_description": cr.perceptual_description,
        "context_note": cr.context_note,
        "cells": [c.__dict__ for c in cr.cells],
        "control_checks": cr.control_checks, "pipeline": cr.pipeline,
        "related_works": cr.related_works, "open_questions": cr.open_questions,
    })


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
