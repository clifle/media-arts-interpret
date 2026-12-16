"""Export the whole platform to a single static JSON for a GitHub Pages site.

Bakes everything the frontend needs into one file so the interface runs with no
backend: the full artwork records, the knowledge graph (vis json), and all ten
lens pages per artwork (offline draft readings). Written to the frontend's
public/ so Vite copies it into the static build.

Usage:
    python -m app.platform.export_static --out ../frontend/public/catalogue.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.models import RoleType, StatementType
from app.platform.dataset import load_dataset
from app.platform.graph import build_graph


def _artwork_json(art) -> dict:
    def role(r):
        return [p.name for p in art.people if p.role == r]

    def stmt(t):
        return " ".join(s.text for s in art.statements if s.type == t)

    cd = ""
    if art.creation_date:
        cd = art.creation_date.raw or art.creation_date.start or ""
        if art.creation_date.end:
            cd = f"{art.creation_date.start}–{art.creation_date.end}"
    return {
        "id": art.id,
        "title": art.title,
        "alternative_titles": art.extra.get("alternative_titles", ""),
        "artists": role(RoleType.ARTIST),
        "collaborators": role(RoleType.COLLABORATOR),
        "technicians": role(RoleType.TECHNICIAN),
        "designers": role(RoleType.DESIGNER),
        "curators": role(RoleType.CURATOR),
        "date": cd,
        "version": art.version or "",
        "edition": art.edition or "",
        "migration_history": art.extra.get("migration_history_note", ""),
        "country": art.country or art.place_of_production or "",
        "owner": [f"{i.name}" + (f" ({i.relation})" if i.relation else "")
                  for i in art.institutions],
        "description": art.short_description or "",
        "artist_statement": stmt(StatementType.ARTIST),
        "curatorial_statement": stmt(StatementType.CURATORIAL) or stmt(StatementType.PRODUCER),
        "rights_holder": (art.rights.holder if art.rights else "") or "",
        "permitted_uses": (art.rights.permitted_uses if art.rights else "") or "",
        "technique": art.extra.get("technique_tags", ""),
        "source_name": art.extra.get("source_name", ""),
        "source_url": art.extra.get("source_url", ""),
        "missing": art.missing_fields(),
        "context": _context_for(art),
        "artist_bio": art.extra.get("artist_bio", ""),
        "artist_bio_sources": [s for s in art.extra.get("artist_bio_sources", "").split("; ") if s],
        "media": _media_of(art),
        "reading_eligible": art.extra.get("reading_eligible", "yes") != "no",
        "reading_ineligible_reason": art.extra.get("reading_ineligible_reason", ""),
        "description_lang": art.extra.get("description_lang", "en"),
    }


def _media_of(art) -> list:
    import json as _json
    try:
        return _json.loads(art.extra.get("media_json", "[]"))
    except Exception:  # noqa: BLE001
        return []


def _context_for(art) -> list[dict]:
    """Web-sourced context blocks for an artwork: exhibition + artist + work."""
    from app.platform.context_data import (
        EXHIBITION_CONTEXT, artist_context_for, artwork_context_for,
    )
    blocks: list[dict] = []
    artist_names = [p.name for p in art.people if p.role.value == "artist"]
    seen = set()
    for name in artist_names:
        ctx = artist_context_for(name)
        if ctx and ctx["subject"] not in seen:
            seen.add(ctx["subject"])
            blocks.append({"kind": "artist", "subject": ctx["subject"],
                           "text": ctx["text"], "sources": ctx["sources"]})
    awc = artwork_context_for(art.version or "", art.title)
    if awc:
        blocks.append({"kind": "artwork", "subject": art.title,
                       "text": awc["text"], "sources": awc["sources"]})
    if (art.version or "").startswith("VIDA"):
        blocks.append({"kind": "exhibition", "subject": EXHIBITION_CONTEXT["title"],
                       "text": EXHIBITION_CONTEXT["text"], "sources": EXHIBITION_CONTEXT["sources"]})
    return blocks


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="../frontend/public/catalogue.json")
    args = p.parse_args(argv)

    ds = load_dataset()
    kg = build_graph(ds)
    # One 'Critical reading' per artwork (the nine Perspective×Method cells + the
    # control checks and pipeline), computed offline. Related works from the graph.
    from app.platform.critical_engine import CriticalEngine
    engine = CriticalEngine(kg, index=None)

    artworks = [_artwork_json(a) for a in ds.artworks]

    critical: dict[str, dict] = {}
    for n, a in enumerate(ds.artworks):
        cr = engine.render(a)
        critical[a.id] = {
            "artwork_id": cr.artwork_id,
            "artwork_title": cr.artwork_title,
            "perceptual_description": cr.perceptual_description,
            "context_note": cr.context_note,
            "cells": [c.__dict__ for c in cr.cells],
            "control_checks": cr.control_checks,
            "pipeline": cr.pipeline,
            "related_works": cr.related_works,
            "open_questions": cr.open_questions,
        }
        if (n + 1) % 25 == 0:
            print(f"  critical readings: {n + 1}/{len(ds.artworks)} artworks")

    lenses = [{"id": "critical_reading", "name": "Critical reading",
               "description": "A single critical reading governed by a 3×3 matrix of "
               "perspectives (Holistic, Fetishistic, Dialectic) × methods (Circular, "
               "Symptomatic, Deconstructive), under anti-reductionist control skills."}]

    graph = kg.to_vis_json()

    from app.platform.patrimonio import DOMAIN_LABELS, load_patrimonio
    pt = load_patrimonio()
    patrimonio = {
        "total": pt.total,
        "domains": {DOMAIN_LABELS.get(k, k): v for k, v in pt.domains.items()},
        "eras": pt.eras,
        "top_manufacturers": pt.top_manufacturers,
    }

    payload = {
        "meta": {
            "artworks": len(artworks),
            "graph_nodes": len(graph["nodes"]),
            "graph_edges": len(graph["edges"]),
            "lenses": len(lenses),
            "patrimonio_objects": pt.total,
            "note": "Static export for GitHub Pages. Lens readings are offline drafts.",
        },
        "patrimonio": patrimonio,
        "artworks": artworks,
        "lenses": lenses,
        "critical": critical,
        "graph": graph,
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    kb = out.stat().st_size / 1024
    print(f"Wrote {out} ({kb:.0f} KB): {len(artworks)} artworks, "
          f"{len(graph['nodes'])} nodes, {len(lenses)} lenses")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
