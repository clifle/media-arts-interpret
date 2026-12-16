"""Platform tests: dataset loading, graph, retrieval, lenses, and API."""

from __future__ import annotations

import pytest

from app.platform.dataset import load_dataset
from app.platform.embeddings import RetrievalIndex
from app.platform.graph import build_graph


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


def test_critical_reading_nine_cells(dataset):
    from app.platform.critical_engine import CriticalEngine

    kg = build_graph(dataset)
    engine = CriticalEngine(kg)
    cr = engine.render(dataset.artworks[0])
    # 3 perspectives × 3 methods = 9 cells
    assert len(cr.cells) == 9
    assert {c.perspective for c in cr.cells} == {"Holistic", "Fetishistic", "Dialectic"}
    assert {c.method for c in cr.cells} == {"Circular", "Symptomatic", "Deconstructive"}
    assert all(c.text and c.required_output for c in cr.cells)
    # control skills present
    names = {c["name"] for c in cr.control_checks}
    assert "Anti-reductionism" in names and "Reflexivity" in names


def test_api_endpoints():
    from fastapi.testclient import TestClient

    from app.platform.api import app

    with TestClient(app) as c:
        h = c.get("/api/health").json()
        assert h["status"] == "ok"
        assert h["lenses"] == 1
        arts = c.get("/api/artworks").json()
        assert arts
        aid = arts[0]["id"]
        assert c.get(f"/api/artworks/{aid}").json()["id"] == aid
        assert c.get(f"/api/artworks/{aid}/graph").json()["nodes"]
        assert c.get("/api/search?q=interactive+installation").json()["results"]
        cr = c.get(f"/api/artworks/{aid}/critical-reading").json()
        assert len(cr["cells"]) == 9
