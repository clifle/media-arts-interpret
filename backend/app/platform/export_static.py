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
from app.platform.embeddings import RetrievalIndex
from app.platform.graph import build_graph
from app.platform.lens_engine import LensEngine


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
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="../frontend/public/catalogue.json")
    args = p.parse_args(argv)

    ds = load_dataset()
    kg = build_graph(ds)
    # No retrieval index needed for the static export: related works come from the
    # graph (fast), and client-side search runs over the baked data.
    engine = LensEngine(kg, index=None)

    artworks = [_artwork_json(a) for a in ds.artworks]

    # Per-artwork lens pages (precomputed offline readings).
    lens_pages: dict[str, list[dict]] = {}
    for n, a in enumerate(ds.artworks):
        lens_pages[a.id] = [
            {
                "lens_id": pg.lens_id, "lens_name": pg.lens_name,
                "reading": pg.reading,
                "related_works": pg.related_works,
                "graph_focus_nodes": pg.graph_focus_nodes,
            }
            for pg in engine.render_all(a, fast=True)
        ]
        if (n + 1) % 25 == 0:
            print(f"  lens pages: {n + 1}/{len(ds.artworks)} artworks")

    lenses = [{"id": l.id, "name": l.name, "description": l.description}
              for l in engine.lenses]

    graph = kg.to_vis_json()

    payload = {
        "meta": {
            "artworks": len(artworks),
            "graph_nodes": len(graph["nodes"]),
            "graph_edges": len(graph["edges"]),
            "lenses": len(lenses),
            "note": "Static export for GitHub Pages. Lens readings are offline drafts.",
        },
        "artworks": artworks,
        "lenses": lenses,
        "lens_pages": lens_pages,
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
