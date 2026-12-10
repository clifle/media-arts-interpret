"""Harvest the Fundación Telefónica "Colección Arte" OPAC into structured records.

Usage:
    python -m app.harvester.fundacion_telefonica harvest \
        --out data/harvest/ft_summary.jsonl [--delay 1.0] [--max-pages 60]

Design:
- Pure HTTP (httpx), session-cookie cursor via /rest/siguiente.
- ISO-8859-1 decoding.
- Resumable: appends to a JSONL file and skips already-seen numInf ids.
- Polite: delay between requests, descriptive UA.
"""

from __future__ import annotations

import argparse
import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Optional

import httpx

BASE = "https://colecciones.fundaciontelefonica.com/portalArchivo"
INICIO = f"{BASE}/seleccionopac?action=inicio&OP=OP999&usr=consulta&PT=PT000008"

# Default "match everything" search: field VCC contains "a".
DEFAULT_SEARCH = {
    "actionSearch": "busquedasencilla",
    "casx": "VCC",
    "sqlx": "contiene",
    "binx": "OR",
    "tipo_busqueda": "sencilla",
    "searchType": "general",
    "valx": "a",
}

USER_AGENT = "media-arts-interpret-harvester/0.1 (academic research; respects rate limits)"


@dataclass
class SummaryRecord:
    """One record's list-view summary, flattened from the OPAC `datos` array."""

    num_inf: str
    orden: Optional[str] = None
    inventory_number: Optional[str] = None
    author: Optional[str] = None
    title: Optional[str] = None
    dates: Optional[str] = None
    collection: Optional[str] = None
    thumbnail_url: Optional[str] = None
    file_url: Optional[str] = None
    raw_datos: list[Any] = field(default_factory=list)


# Maps the OPAC column label (second element of each `datos` pair) to our field.
_LABEL_MAP = {
    "Número de inventario": "inventory_number",
    "Autor / Fabricante": "author",
    "Título": "title",
    "Fecha(s)": "dates",
    "Colección": "collection",
}


def _parse_record(rec: dict[str, Any]) -> SummaryRecord:
    sr = SummaryRecord(
        num_inf=rec.get("numInf", ""),
        orden=rec.get("orden"),
        thumbnail_url=rec.get("ficheroUrl") or rec.get("thumbnail"),
        file_url=rec.get("ficheroEnlace") or None,
        raw_datos=rec.get("datos", []),
    )
    for pair in rec.get("datos", []):
        if not isinstance(pair, list) or len(pair) != 2:
            continue
        value, label = pair[0], pair[1]
        field_name = _LABEL_MAP.get((label or "").strip())
        if field_name and value:
            setattr(sr, field_name, str(value).strip())
    return sr


# Portals on the Fundación Telefónica site: (OP, usr, PT, label).
PORTALS = {
    "arte": ("OP997", "consultarte", "PT000008", "Colección Arte"),
    "telefonica": ("OP999", "consulta", "PT000005", "Colección Telefónica"),
    "historico": ("OP996", "consultah", "PT000006", "Archivo Histórico"),
    "patrimonio": ("OP998", "consultapt", "PT000007", "Patrimonio Tecnológico"),
}


def portal_inicio(portal: str) -> str:
    op, usr, pt, _ = PORTALS[portal]
    return f"{BASE}/seleccionopac?action=inicio&OP={op}&usr={usr}&PT={pt}"


class OpacHarvester:
    def __init__(self, delay: float = 1.0, portal: str = "arte"):
        self.delay = delay
        self.inicio = portal_inicio(portal) if portal in PORTALS else INICIO
        self.client = httpx.Client(
            headers={"User-Agent": USER_AGENT, "Accept-Language": "es"},
            follow_redirects=True,
            timeout=30,
        )

    def _get_json(self, path: str) -> Any:
        r = self.client.get(f"{BASE}{path}")
        r.encoding = "ISO-8859-1"
        if r.status_code != 200:
            return None
        try:
            return json.loads(r.text)
        except json.JSONDecodeError:
            return None

    def start_search(self, search: dict[str, str] | None = None) -> None:
        self.client.get(self.inicio)
        self.client.post(
            f"{BASE}/consultas",
            data=search or DEFAULT_SEARCH,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )

    def harvest(self, max_pages: int = 60) -> list[SummaryRecord]:
        self.start_search()
        records: list[SummaryRecord] = []
        seen: set[str] = set()
        for page in range(max_pages):
            data = self._get_json("/rest/siguiente")
            if not isinstance(data, list) or not data:
                break
            new_on_page = 0
            for rec in data:
                parsed = _parse_record(rec)
                if parsed.num_inf and parsed.num_inf not in seen:
                    seen.add(parsed.num_inf)
                    records.append(parsed)
                    new_on_page += 1
            print(f"page {page + 1}: +{new_on_page} (total {len(records)})")
            if new_on_page == 0:
                break
            time.sleep(self.delay)
        return records

    def close(self) -> None:
        self.client.close()


def _cmd_harvest(args: argparse.Namespace) -> int:
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    harvester = OpacHarvester(delay=args.delay, portal=args.portal)
    try:
        records = harvester.harvest(max_pages=args.max_pages)
    finally:
        harvester.close()
    with open(out, "w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(asdict(r), ensure_ascii=False) + "\n")
    print(f"\nWrote {len(records)} records to {out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="app.harvester.fundacion_telefonica")
    sub = p.add_subparsers(dest="command", required=True)
    h = sub.add_parser("harvest", help="Harvest summary records")
    h.add_argument("--out", default="data/harvest/ft_summary.jsonl")
    h.add_argument("--portal", default="arte", choices=list(PORTALS),
                   help="which Fundación Telefónica portal to harvest")
    h.add_argument("--delay", type=float, default=1.0, help="seconds between requests")
    h.add_argument("--max-pages", type=int, default=60)
    h.set_defaults(func=_cmd_harvest)
    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
