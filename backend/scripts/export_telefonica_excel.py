"""Export the harvested Fundación Telefónica data to downloadable Excel files.

Produces:
  - coleccion_arte.xlsx          (1,171 Colección Arte records, detail fields)
  - patrimonio_tecnologico.xlsx  (4,899 Patrimonio Tecnológico summary records)
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1] / "data"
OUT = ROOT / "harvest"


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.open(encoding="utf-8")]


def export_arte() -> None:
    rows = load(OUT / "ft_detail.jsonl")
    flat = []
    for r in rows:
        flat.append({
            "Inventory number": r.get("inventory_number"),
            "Title": r.get("title"),
            "Other titles / series": r.get("other_titles_series"),
            "Author/a": r.get("author"),
            "Manufacturer": r.get("manufacturer"),
            "Date": r.get("date") or r.get("summary_dates"),
            "Technique": r.get("technique"),
            "Material": r.get("material"),
            "Measurements": r.get("measurements"),
            "Document type": r.get("document_type"),
            "Collection(s)": "; ".join(r.get("collections") or []),
            "Description (Comentario)": r.get("comment"),
            "Visits": r.get("visits"),
            "Source": "Fundación Telefónica — Colección Arte OPAC "
                      "(https://colecciones.fundaciontelefonica.com/portalArchivo/)",
        })
    df = pd.DataFrame(flat)
    out = OUT / "coleccion_arte.xlsx"
    df.to_excel(out, index=False, sheet_name="Coleccion Arte")
    print(f"Wrote {out}  ({len(df)} rows)")


def export_patrimonio() -> None:
    rows = load(OUT / "pt_summary.jsonl")
    flat = []
    for r in rows:
        flat.append({
            "Inventory number": r.get("inventory_number"),
            "Title": r.get("title"),
            "Author / Manufacturer": r.get("author"),
            "Date(s)": r.get("dates"),
            "Collection": r.get("collection"),
            "Source": "Fundación Telefónica — Patrimonio Tecnológico OPAC "
                      "(https://colecciones.fundaciontelefonica.com/portalArchivo/)",
        })
    df = pd.DataFrame(flat)
    out = OUT / "patrimonio_tecnologico.xlsx"
    df.to_excel(out, index=False, sheet_name="Patrimonio Tecnologico")
    print(f"Wrote {out}  ({len(df)} rows)")


if __name__ == "__main__":
    export_arte()
    export_patrimonio()
