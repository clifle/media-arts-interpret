"""Platform tests: dataset loading, graph, retrieval, lenses, and API."""

from __future__ import annotations

import pytest

from app.platform.dataset import load_dataset
from app.platform.embeddings import RetrievalIndex
from app.platform.graph import build_graph
from app.platform.lens_engine import LensEngine


@pytest.fixture(scope="module")
def dataset():
    ds = load_dataset()
    if not ds.artworks:
        pytest.skip("no harvested corpus present")
    return ds


def test_dataset_loads(dataset):
    assert len(dataset.artworks) > 50
    # every artwork has an id and a title
    assert all(a.id and a.title for a in dataset.artworks)


def test_graph_has_expected_types(dataset):
    kg = build_graph(dataset)
    stats = kg.stats()
    assert stats.nodes > 100
    for t in ("Artwork", "Person", "Country", "Version", "Rights"):
        assert t in stats.by_type


def test_shared_connections(dataset):
    kg = build_graph(dataset)
    art = dataset.artworks[0]
    related = kg.shared_connections(art.id)
    assert isinstance(related, list)


def test_retrieval_returns_hits(dataset):
    idx = RetrievalIndex().build(dataset)
    hits = idx.search("robot artificial life", top_k=5)
    assert hits
    assert all(0.0 <= h.score <= 1.0001 for h in hits)


def test_ten_lenses_render(dataset):
    kg = build_graph(dataset)
    idx = RetrievalIndex().build(dataset)
    engine = LensEngine(kg, idx)
    assert len(engine.lenses) == 10
    pages = engine.render_all(dataset.artworks[0])
    assert len(pages) == 10
    assert all(p.reading for p in pages)


def test_api_endpoints():
    from fastapi.testclient import TestClient

    from app.platform.api import app

    with TestClient(app) as c:
        h = c.get("/api/health").json()
        assert h["status"] == "ok"
        assert h["lenses"] == 10
        arts = c.get("/api/artworks").json()
        assert arts
        aid = arts[0]["id"]
        assert c.get(f"/api/artworks/{aid}").json()["id"] == aid
        assert c.get(f"/api/artworks/{aid}/graph").json()["nodes"]
        assert c.get("/api/search?q=interactive+installation").json()["results"]
        page = c.get(f"/api/artworks/{aid}/lenses/material_technical").json()
        assert page["reading"]
