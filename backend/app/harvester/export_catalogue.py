"""Export the unified media-art catalogue to Excel.

Combines two provenanced sources into one workbook:
  - VIDA works harvested from the web (media art: artificial life / robotics /
    AI / generative / net art), with full descriptions and source URLs.
  - The Spain-connected media/technology subset from the Fundación Telefónica
    OPAC detail harvest (optional second sheet).

Output sheets:
  - "vida_media_art": the VIDA artworks (primary media-art catalogue)
  - "telefonica_spain_tech": OPAC works passing the Spain+tech filter
  - "sources": provenance / attribution

Usage:
    python -m app.harvester.export_catalogue \
        --vida data/vida/vida_works.jsonl \
        --detail data/harvest/ft_detail.jsonl \
        --out data/harvest/spanish-media-art-works.xlsx
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from app.harvester.filter_spain import evaluate, load

VIDA_COLUMNS = [
    "edition", "year", "prize", "artist", "title", "country",
    "discipline", "tags", "description", "source_name", "source_url",
]


def _load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.open(encoding="utf-8")]


def vida_rows(path: Path) -> list[dict]:
    rows = []
    for w in _load_jsonl(path):
        rows.append(
            {
                "edition": w.get("edition"),
                "year": w.get("year"),
                "prize": w.get("prize"),
                "artist": w.get("artist"),
                "title": w.get("title"),
                "country": w.get("country"),
                "discipline": w.get("discipline"),
                "tags": "; ".join(w.get("tags") or []),
                "description": w.get("description"),
                "source_name": w.get("source_name"),
                "source_url": w.get("source_url"),
            }
        )
    return rows


def telefonica_rows(path: Path, min_metadata: int) -> list[dict]:
    rows = []
    for rec in load(path) if path.exists() else []:
        fr = evaluate(rec, min_metadata=min_metadata)
        if not fr.keep:
            continue
        rows.append(
            {
                "inventory_number": rec.get("inventory_number"),
                "title": rec.get("title"),
                "author": rec.get("author"),
                "date": rec.get("date"),
                "collections": "; ".join(rec.get("collections") or []),
                "description": rec.get("comment"),
                "spain_signals": "; ".join(fr.spain_signals),
                "tech_signals": "; ".join(fr.tech_signals),
                "source_name": "Fundación Telefónica — Colección Arte (OPAC)",
            }
        )
    return rows


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="app.harvester.export_catalogue")
    p.add_argument("--vida", default="data/vida/vida_works.jsonl")
    p.add_argument("--detail", default="data/harvest/ft_detail.jsonl")
    p.add_argument("--out", default="data/harvest/spanish-media-art-works.xlsx")
    p.add_argument("--min-metadata", type=int, default=2)
    p.add_argument("--spain-only", action="store_true",
                   help="VIDA sheet: keep only Spanish-country works")
    args = p.parse_args(argv)

    vida = vida_rows(Path(args.vida))
    if args.spain_only:
        vida = [r for r in vida if (r["country"] or "").lower() in ("spain", "españa")]
    telefonica = telefonica_rows(Path(args.detail), args.min_metadata)

    sources = [
        {"source": "VIDA – Fundación Telefónica (Art & Artificial Life Awards, 1999–2014)",
         "via": "Monoskop edition PDFs; Daniel G. Andújar Archive; Cornell Univ. Library",
         "note": "Individual VIDA artworks are not in the Telefónica OPAC; compiled from these public sources."},
        {"source": "Fundación Telefónica — Colección Arte OPAC",
         "via": "https://colecciones.fundaciontelefonica.com/portalArchivo/",
         "note": "Spain + technology filtered subset of the 1,171-record detail harvest."},
    ]

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(out, engine="openpyxl") as xw:
        pd.DataFrame(vida, columns=VIDA_COLUMNS).to_excel(
            xw, sheet_name="vida_media_art", index=False
        )
        pd.DataFrame(telefonica).to_excel(
            xw, sheet_name="telefonica_spain_tech", index=False
        )
        pd.DataFrame(sources).to_excel(xw, sheet_name="sources", index=False)

    print(f"Wrote {out}")
    print(f"  vida_media_art: {len(vida)} works")
    print(f"  telefonica_spain_tech: {len(telefonica)} works")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
