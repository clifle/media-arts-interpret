"""Load the harvested corpus into canonical Artwork objects for the platform.

Single entry point the graph / embeddings / lens layers all build on, so the
whole platform runs off app.models.Artwork regardless of source.
"""

from __future__ import annotations

import json
from pathlib import Path

from app.harvester.filter_spain import evaluate
from app.harvester.to_artwork import vida_to_artwork
from app.models import Artwork, Dataset

# Resolve data relative to the backend package root, not the current working
# directory (which differs between local dev and a deployed container).
_BACKEND_ROOT = Path(__file__).resolve().parents[2]  # .../backend


def _first_existing(*candidates: Path) -> Path:
    for c in candidates:
        if c.exists():
            return c
    return candidates[-1]


# Prefer the ENRICHED file (English descriptions, bio, media, eligibility), then
# the raw merged VIDA, then the committed deploy copy.
DEFAULT_VIDA = _first_existing(
    _BACKEND_ROOT / "data/deploy/works_enriched.jsonl",
    _BACKEND_ROOT / "data/vida/vida_merged.jsonl",
    _BACKEND_ROOT / "data/deploy/vida_merged.jsonl",
)
DEFAULT_DETAIL = _first_existing(
    _BACKEND_ROOT / "data/harvest/ft_detail.jsonl",
    _BACKEND_ROOT / "data/deploy/ft_detail.jsonl",
)


def load_vida(path: Path = DEFAULT_VIDA) -> list[Artwork]:
    if not path.exists():
        return []
    return [vida_to_artwork(json.loads(line)) for line in path.open(encoding="utf-8")]


def load_telefonica(path: Path = DEFAULT_DETAIL, min_metadata: int = 2) -> list[Artwork]:
    if not path.exists():
        return []
    from app.harvester.export_full_schema import telefonica_to_artwork

    arts: list[Artwork] = []
    for line in path.open(encoding="utf-8"):
        rec = json.loads(line)
        fr = evaluate(rec, min_metadata=min_metadata)
        if fr.keep:
            arts.append(telefonica_to_artwork(rec, fr))
    return arts


def load_dataset(
    vida_path: Path = DEFAULT_VIDA,
    detail_path: Path = DEFAULT_DETAIL,
    include_telefonica: bool = True,
) -> Dataset:
    artworks = load_vida(vida_path)
    if include_telefonica:
        artworks += load_telefonica(detail_path)
    # ensure unique ids
    seen: set[str] = set()
    unique: list[Artwork] = []
    for a in artworks:
        aid = a.id
        n = 1
        while aid in seen:
            n += 1
            aid = f"{a.id}-{n}"
        a.id = aid
        seen.add(aid)
        unique.append(a)
    return Dataset(source_file="vida_merged + telefonica_spain_tech", artworks=unique)


if __name__ == "__main__":
    ds = load_dataset()
    print(f"Loaded {len(ds.artworks)} artworks")
    print(json.dumps(ds.ingestion_report()["completeness"][:3], ensure_ascii=False, indent=1))
