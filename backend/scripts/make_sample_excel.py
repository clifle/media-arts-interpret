"""Generate a small sample Excel resembling a Spanish media-art works sheet.

This is placeholder data so the ingestion pipeline can be exercised end-to-end
until the real file is provided. Run:

    python scripts/make_sample_excel.py samples/spanish-media-art-works.xlsx
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROWS = [
    {
        "Title": "Tiempo líquido",
        "Artist": "Marina Núñez; José Díaz (programming)",
        "Collaborator": "Estudio Mombaça",
        "Technician": "Ana Ruiz (sound)",
        "Curator": "Carlos Trigueros",
        "Date": "1998-2001",
        "Place of production": "Madrid",
        "Country": "Spain",
        "Version": "2.0",
        "Edition": "1/3",
        "Description": "Interactive video installation exploring liquid time.",
        "Artist statement": "The work questions how memory dissolves across media.",
        "Curatorial statement": "A landmark of early Spanish interactive art.",
        "Rights holder": "Marina Núñez",
        "Permitted uses": "Exhibition and research; no commercial reuse.",
        "Holding institution": "MNCARS",
        "Collection": "Colección de Arte Contemporáneo",
        "Migration history": "Betacam -> MiniDV -> ProRes; CRT -> flat panel",
        "Video": "https://example.org/media/tiempo-liquido.mp4",
        "Document": "https://example.org/docs/tiempo-liquido.pdf",
    },
    {
        "Title": "Red/Net",
        "Artist": "Antoni Muntadas",
        "Designer": "Laia Vidal",
        "Curator": "Berta Sichel",
        "Date": "2003",
        "Place of production": "Barcelona",
        "Country": "Spain",
        "Version": "1.0",
        "Edition": "AP",
        "Description": "Net-art piece mapping information flows.",
        "Artist statement": "",
        "Curatorial statement": "Examines the architecture of the early web.",
        "Rights holder": "Antoni Muntadas",
        "Permitted uses": "Online display permitted.",
        "Holding institution": "MACBA",
        "Collection": "",
        "Migration history": "Flash -> HTML5 emulation",
        "Audio": "https://example.org/media/rednet.mp3",
        "Link": "https://example.org/rednet",
    },
    {
        "Title": "Oráculo",
        "Artist": "Daniel Canogar",
        "Technician": "Pau Serra (electronics)",
        "Date": "2011",
        "Place of production": "Madrid",
        "Country": "Spain",
        "Description": "Generative LED sculpture fed by live data.",
        "Rights holder": "Daniel Canogar",
        "Holding institution": "Fundación Telefónica",
        "Video": "https://example.org/media/oraculo.mov",
    },
]


def main(out_path: str) -> int:
    df = pd.DataFrame(ROWS)
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    df.to_excel(out_path, index=False)
    print(f"Wrote {out_path} with {len(df)} rows and {len(df.columns)} columns.")
    return 0


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "samples/spanish-media-art-works.xlsx"
    raise SystemExit(main(out))
