"""Export the catalogue to Excel using the full per-artwork documentation schema.

One row per artwork, one column per requested field:

  ID | Title | Alternative titles | Artists | Collaborators | Technicians |
  Designers | Curators | Creation date | Version | Edition | Migration history |
  Country/place of production | Current owner / collection / institution |
  Short factual description | Artist statement | Curatorial/Producer statement |
  Rights holder | Permitted uses | Technique/medium | Source | Source URL |
  Missing fields

Empty cells mean the source does not document that field (flagged in
"Missing fields"); nothing is invented.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from app.harvester.to_artwork import vida_to_artwork
from app.harvester.filter_spain import evaluate, load as load_detail
from app.models import Artwork, RoleType, StatementType

COLUMNS = [
    "ID",
    "Title",
    "Alternative titles",
    "Artists",
    "Collaborators",
    "Technicians",
    "Designers",
    "Curators",
    "Creation date / range",
    "Version",
    "Edition / award",
    "Migration history",
    "Country / place of production",
    "Current owner / collection / institution",
    "Short factual description",
    "Artist statement",
    "Curatorial / Producer statement",
    "Rights holder",
    "Permitted uses",
    "Technique / medium",
    "Source",
    "Source URL",
    "Missing fields",
]


def _names(art: Artwork, role: RoleType) -> str:
    return "; ".join(p.name for p in art.people if p.role == role)


def _statement(art: Artwork, stype: StatementType) -> str:
    return " ".join(s.text for s in art.statements if s.type == stype)


def artwork_to_row(art: Artwork) -> dict:
    owner = "; ".join(
        f"{i.name} ({i.relation})" if i.relation else i.name for i in art.institutions
    )
    cd = ""
    if art.creation_date:
        cd = str(art.creation_date.raw or art.creation_date.start or "")
        if art.creation_date.end:
            cd = f"{art.creation_date.start}–{art.creation_date.end}"
        cd = cd.replace(".0", "")
    migration = "; ".join(
        f"{m.from_version or ''}→{m.to_version or ''}: {m.description or ''}".strip(": ")
        for m in art.migration_history
    ) or art.extra.get("migration_history_note", "")
    return {
        "ID": art.id,
        "Title": art.title,
        "Alternative titles": art.extra.get("alternative_titles", ""),
        "Artists": _names(art, RoleType.ARTIST),
        "Collaborators": _names(art, RoleType.COLLABORATOR),
        "Technicians": _names(art, RoleType.TECHNICIAN),
        "Designers": _names(art, RoleType.DESIGNER),
        "Curators": _names(art, RoleType.CURATOR),
        "Creation date / range": cd,
        "Version": art.version or "",
        "Edition / award": art.edition or "",
        "Migration history": migration,
        "Country / place of production": art.country or art.place_of_production or "",
        "Current owner / collection / institution": owner,
        "Short factual description": art.short_description or "",
        "Artist statement": _statement(art, StatementType.ARTIST),
        "Curatorial / Producer statement": _statement(art, StatementType.CURATORIAL)
        or _statement(art, StatementType.PRODUCER),
        "Rights holder": (art.rights.holder if art.rights else "") or "",
        "Permitted uses": (art.rights.permitted_uses if art.rights else "") or "",
        "Technique / medium": art.extra.get("technique_tags", ""),
        "Source": art.extra.get("source_name", ""),
        "Source URL": art.extra.get("source_url", ""),
        "Missing fields": "; ".join(art.missing_fields()),
    }


# --- Telefónica OPAC record -> Artwork (reuse detail fields) --------------
def telefonica_to_artwork(rec: dict, fr) -> Artwork:
    from app.harvester.to_artwork import _slug
    from app.models import DateRange, Institution, Person, Rights, Statement

    art_id = _slug("ft", rec.get("inventory_number") or rec.get("title") or "")
    people = []
    if rec.get("author"):
        people.append(
            Person(id=_slug("person", rec["author"]), name=rec["author"].strip(),
                   role=RoleType.ARTIST)
        )
    insts = [
        Institution(id=_slug("org", c), name=c, relation="collection")
        for c in (rec.get("collections") or [])
    ]
    statements = []
    if rec.get("comment"):
        statements.append(
            Statement(id=_slug("stmt", art_id), type=StatementType.CURATORIAL,
                      text=rec["comment"], author="Fundación Telefónica (catalogue)")
        )
    date = rec.get("date") or rec.get("summary_dates")
    return Artwork(
        id=art_id,
        title=rec.get("title") or "Untitled",
        short_description=rec.get("comment"),
        creation_date=DateRange(raw=date, start=date) if date else None,
        country="Spain (collection context)",
        place_of_production=None,
        version=None,
        edition=None,
        people=people,
        institutions=insts,
        statements=statements,
        rights=Rights(
            id=_slug("rights", art_id),
            holder=rec.get("author"),
            permitted_uses="Catalogue metadata from the public OPAC; verify with the "
            "holding institution before reuse.",
        ),
        extra={
            "technique_tags": "; ".join(fr.tech_signals),
            "source_name": "Fundación Telefónica — Colección Arte (OPAC)",
            "source_url": "https://colecciones.fundaciontelefonica.com/portalArchivo/",
            "measurements": rec.get("measurements") or "",
            "inventory_number": rec.get("inventory_number") or "",
            "migration_history_note": "Not documented in the OPAC.",
        },
    )


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="app.harvester.export_full_schema")
    p.add_argument("--vida", default="data/vida/vida_merged.jsonl")
    p.add_argument("--detail", default="data/harvest/ft_detail.jsonl")
    p.add_argument("--out", default="data/harvest/spanish-media-art-works.xlsx")
    p.add_argument("--min-metadata", type=int, default=2)
    args = p.parse_args(argv)

    vida_rows = []
    vida_path = Path(args.vida)
    if vida_path.exists():
        for line in vida_path.open(encoding="utf-8"):
            art = vida_to_artwork(json.loads(line))
            vida_rows.append(artwork_to_row(art))

    ft_rows = []
    detail_path = Path(args.detail)
    if detail_path.exists():
        for rec in load_detail(detail_path):
            fr = evaluate(rec, min_metadata=args.min_metadata)
            if fr.keep:
                ft_rows.append(artwork_to_row(telefonica_to_artwork(rec, fr)))

    sources = [
        {"source": "VIDA – Fundación Telefónica (Art & Artificial Life Awards, 1999–2014)",
         "via": "Monoskop edition PDFs; Daniel G. Andújar Archive; Cornell University Library",
         "note": "Individual VIDA artworks are not in the Telefónica OPAC; compiled from public sources. "
                 "Descriptions paraphrased/condensed for licensing compliance."},
        {"source": "Fundación Telefónica — Colección Arte OPAC",
         "via": "https://colecciones.fundaciontelefonica.com/portalArchivo/",
         "note": "Spain + technology filtered subset of the 1,171-record detail harvest."},
    ]

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(out, engine="openpyxl") as xw:
        pd.DataFrame(vida_rows, columns=COLUMNS).to_excel(
            xw, sheet_name="vida_media_art", index=False
        )
        pd.DataFrame(ft_rows, columns=COLUMNS).to_excel(
            xw, sheet_name="telefonica_spain_tech", index=False
        )
        pd.DataFrame(sources).to_excel(xw, sheet_name="sources", index=False)

    print(f"Wrote {out}")
    print(f"  vida_media_art: {len(vida_rows)} works x {len(COLUMNS)} fields")
    print(f"  telefonica_spain_tech: {len(ft_rows)} works")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
