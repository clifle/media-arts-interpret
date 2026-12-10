"""Export harvested + filtered records to an Excel workbook.

Produces an .xlsx with columns aligned to the platform's documentation fields,
plus the filter's audit columns (why each record was kept). Two sheets:
  - "works": the filtered Spanish media/technology works
  - "all_filter_audit": every record with its filter signals (for transparency)

Usage:
    python -m app.harvester.export_excel \
        --detail data/harvest/ft_detail.jsonl \
        --out data/harvest/spanish-media-art-works.xlsx \
        --min-metadata 1
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from app.harvester.filter_spain import evaluate, load

SOURCE_PORTAL = (
    "Fundación Telefónica — Colección Arte "
    "(https://colecciones.fundaciontelefonica.com/portalArchivo/)"
)

# Column order for the "works" sheet, mapped to the platform's documentation model.
WORKS_COLUMNS = [
    "inventory_number",
    "title",
    "other_titles_series",
    "author",
    "manufacturer",
    "date",
    "technique",
    "material",
    "measurements",
    "document_type",
    "collections",
    "description",       # from Comentario
    "spain_signals",
    "tech_signals",
    "metadata_score",
    "thumbnail_url",
    "source_portal",
]


def _row(rec: dict, fr) -> dict:
    return {
        "inventory_number": rec.get("inventory_number"),
        "title": rec.get("title"),
        "other_titles_series": rec.get("other_titles_series"),
        "author": rec.get("author"),
        "manufacturer": rec.get("manufacturer"),
        "date": rec.get("date") or rec.get("summary_dates"),
        "technique": rec.get("technique"),
        "material": rec.get("material"),
        "measurements": rec.get("measurements"),
        "document_type": rec.get("document_type"),
        "collections": "; ".join(rec.get("collections") or []),
        "description": rec.get("comment"),
        "spain_signals": "; ".join(fr.spain_signals),
        "tech_signals": "; ".join(fr.tech_signals),
        "metadata_score": fr.metadata_score,
        "thumbnail_url": rec.get("thumbnail_url"),
        "source_portal": SOURCE_PORTAL,
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="app.harvester.export_excel")
    p.add_argument("--detail", default="data/harvest/ft_detail.jsonl")
    p.add_argument("--out", default="data/harvest/spanish-media-art-works.xlsx")
    p.add_argument("--min-metadata", type=int, default=1)
    args = p.parse_args(argv)

    records = load(Path(args.detail))
    works_rows = []
    audit_rows = []
    for rec in records:
        fr = evaluate(rec, min_metadata=args.min_metadata)
        audit_rows.append(
            {
                "inventory_number": rec.get("inventory_number"),
                "title": rec.get("title"),
                "author": rec.get("author"),
                "keep": fr.keep,
                "reason": fr.reason,
                "spain_signals": "; ".join(fr.spain_signals),
                "tech_signals": "; ".join(fr.tech_signals),
                "metadata_score": fr.metadata_score,
                "collections": "; ".join(rec.get("collections") or []),
            }
        )
        if fr.keep:
            works_rows.append(_row(rec, fr))

    works_df = pd.DataFrame(works_rows, columns=WORKS_COLUMNS)
    audit_df = pd.DataFrame(audit_rows)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(out, engine="openpyxl") as xw:
        works_df.to_excel(xw, sheet_name="works", index=False)
        audit_df.to_excel(xw, sheet_name="all_filter_audit", index=False)

    print(f"Wrote {out}")
    print(f"  works sheet: {len(works_df)} rows")
    print(f"  audit sheet: {len(audit_df)} rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
