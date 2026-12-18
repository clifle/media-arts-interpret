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

# Prefer the locally-downloaded manifest (same-origin images that actually load);
# fall back to the archive-URL manifest only if the local one is absent.
_VIDA_IMAGES_LOCAL = Path(__file__).resolve().parents[2] / "data/deploy/vida_images_local.json"
_VIDA_IMAGES_PATH = Path(__file__).resolve().parents[2] / "data/deploy/vida_images.json"


def _load_vida_images() -> dict:
    path = _VIDA_IMAGES_LOCAL if _VIDA_IMAGES_LOCAL.exists() else _VIDA_IMAGES_PATH
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def _norm_title(t: str) -> str:
    """Normalise a title for matching: lowercase, unify quotes/dashes, strip."""
    t = (t or "").strip().lower()
    for a, b in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"'),
                 ("–", "-"), ("—", "-")):
        t = t.replace(a, b)
    return " ".join(t.split())


def _build_image_index(raw: dict) -> dict:
    """Index the vida_images file by normalised title (the VIDA edition stored
    there does not match the dataset's prize-named ``edition`` field, so title
    is the reliable join key)."""
    idx = {}
    for key, entry in raw.items():
        _, _, title = key.partition("||")
        idx.setdefault(_norm_title(title), entry)
    return idx


def _base_title(t: str) -> str:
    """Title without any parenthetical/subtitle part, for loose matching."""
    t = _norm_title(t)
    for cut in (" (", " - ", ":"):
        if cut in t:
            t = t.split(cut, 1)[0]
    return t.strip()


_VIDA_IMAGES = _load_vida_images()
_IMAGE_INDEX = _build_image_index(_VIDA_IMAGES)
_IMAGE_INDEX_BASE = {_base_title(k): v for k, v in _IMAGE_INDEX.items()}


def _images_of(art) -> list[dict]:
    """Real archived images for a work, matched by normalised title.

    Tries an exact normalised-title match first, then a looser match on the
    base title (subtitle/parenthetical dropped) to absorb small variations.
    Each entry: {url, source}. Falls back to an empty list so the frontend
    renders its generative cover instead.
    """
    entry = _IMAGE_INDEX.get(_norm_title(art.title))
    if not entry:
        entry = _IMAGE_INDEX_BASE.get(_base_title(art.title))
    if not entry:
        return []
    src = entry.get("source", "")
    out = []
    for im in entry.get("images", []):
        if isinstance(im, dict):
            # local manifest: {local, source, archive}
            out.append({
                "url": im.get("local") or im.get("archive") or "",
                "source": im.get("source", src),
                "archive": im.get("archive", ""),
            })
        else:
            # archive-URL manifest fallback: bare URL string
            out.append({"url": im, "source": src})
    return out


def _video_thumb(m: dict) -> str:
    """A thumbnail image URL for a video media item, when derivable."""
    prov = (m.get("provider") or "").lower()
    vid = m.get("id") or ""
    if prov == "youtube" and vid:
        return f"https://img.youtube.com/vi/{vid}/hqdefault.jpg"
    # Vimeo needs an API call to resolve a thumb; skip (we attach the player).
    return ""


def _cover_of(images: list[dict], media: list[dict]) -> dict | None:
    """Pick the representative cover/thumbnail for a work.

    Priority: a real downloaded/archived image → a web image in the media set →
    a video thumbnail (e.g. YouTube). Returns {url, source} or None so the card
    falls back to the generative gradient only when nothing at all exists.
    """
    if images:
        return {"url": images[0]["url"], "source": images[0].get("source", "")}
    for m in media:
        if m.get("type") == "image" and m.get("url"):
            return {"url": m["url"], "source": m.get("source", "")}
    for m in media:
        if m.get("type") == "video":
            t = _video_thumb(m)
            if t:
                return {"url": t, "source": m.get("source", "")}
    return None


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
        "images": _images_of(art),
        "cover": _cover_of(_images_of(art), _media_of(art)),
        "reading_eligible": art.extra.get("reading_eligible", "yes") != "no",
        "reading_ineligible_reason": art.extra.get("reading_ineligible_reason", ""),
        "description_lang": art.extra.get("description_lang", "en"),
        "description_en": art.extra.get("description_en", art.short_description or ""),
        "description_es": art.extra.get("description_original", "")
        if art.extra.get("description_lang") == "es" else "",
    }


def _media_of(art) -> list:
    import json as _json
    try:
        return _json.loads(art.extra.get("media_json", "[]"))
    except Exception:  # noqa: BLE001
        return []


def _build_search_index(ds) -> dict:
    """Compact semantic search index baked into the static site.

    Builds a shared vocabulary of content terms (EN + ES) and a sparse TF vector
    per artwork over that vocabulary, L2-normalised. The frontend embeds a query
    the same way and ranks by cosine — genuine vector semantic search, no backend.
    When AI_PROVIDER=openai is set, the backend API uses real OpenAI+Qdrant instead.
    """
    import math
    import re
    from collections import Counter

    STOP = set("the a an of and or to in on for with by from as at is are be this that "
               "el la los las de y o en un una con por para que se su al del lo es "
               "una uno sus como más o e".split())

    def toks(text: str) -> list[str]:
        return [w for w in re.findall(r"[a-záéíóúñü]{3,}", (text or "").lower())
                if w not in STOP]

    docs: dict[str, list[str]] = {}
    df: Counter = Counter()
    for a in ds.artworks:
        text = " ".join([
            a.title, a.extra.get("technique_tags", ""), a.country or "",
            a.extra.get("description_en", ""), a.extra.get("description_original", ""),
            " ".join(p.name for p in a.people),
        ])
        t = toks(text)
        docs[a.id] = t
        for w in set(t):
            df[w] += 1

    # vocabulary: terms appearing in 2..60% of docs (drop ultra-rare & ultra-common)
    n = max(len(ds.artworks), 1)
    vocab = sorted(w for w, c in df.items() if 2 <= c <= 0.6 * n)
    idx = {w: i for i, w in enumerate(vocab)}
    idf = {w: math.log(n / df[w]) for w in vocab}

    vectors: dict[str, dict] = {}  # id -> {dim: weight} sparse, normalised
    for aid, t in docs.items():
        tf = Counter(t)
        vec = {idx[w]: tf[w] * idf[w] for w in tf if w in idx}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        vectors[aid] = {str(k): round(v / norm, 4) for k, v in vec.items()}

    return {"vocab": vocab, "idf": {w: round(idf[w], 4) for w in vocab}, "vectors": vectors}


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
            "context_essay": cr.context_essay,
        }
        if (n + 1) % 25 == 0:
            print(f"  critical readings: {n + 1}/{len(ds.artworks)} artworks")
            engine.save_cache()
    engine.save_cache()

    lenses = [{"id": "critical_reading", "name": "Critical reading",
               "description": "A single critical reading governed by a 3×3 matrix of "
               "perspectives (Holistic, Fetishistic, Dialectic) × methods (Circular, "
               "Symptomatic, Deconstructive), under anti-reductionist control skills."}]

    graph = kg.to_vis_json()

    # Precomputed semantic-search vectors for the static site (so the Catalogue
    # search is genuine vector/cosine semantic search, not substring). Uses the
    # OpenAI embedder if AI_PROVIDER=openai, else a compact deterministic one.
    search_index = _build_search_index(ds)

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
        "search_index": search_index,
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
