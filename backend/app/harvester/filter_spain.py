"""Filter harvested records to Spanish media / technology-connected art.

The catalog has no country or medium field, so "connected with Spain" and
"related to technological development" are inferred transparently from signals
across the fields that ARE populated (author, title, comment, collections,
dates, measurements). Every kept record records WHY it matched (its signals and
a metadata-quality score), so the filter is auditable and tunable.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

# --- signal vocabularies -------------------------------------------------

SPAIN_TERMS = [
    "españa", "espanol", "espanola", "madrid", "barcelona", "valencia",
    "sevilla", "bilbao", "galicia", "cataluna", "catalan", "andaluc",
    "pais vasco", "euskadi", "telefonica", "guernica", "guggenheim bilbao",
    "reina sofia", "arco", "fundacion telefonica",
]

# Collections that are Spanish-context / tech-culture programs in this archive.
SPAIN_COLLECTIONS = {"telos", "figuracion renovadora", "cubismo"}

TECH_TERMS = [
    "digital", "video", "electron", "interactiv", "net art", "net-art",
    "software", "ordenador", "computaci", "computer", "pantalla", "led",
    "algoritm", "robot", "internet", " web ", "new media", "nuevos medios",
    "tecnolog", "inteligencia artificial", "vida artificial", "generativ",
    "sonoro", "sonora", "instalacion", "multimedia", "cibern", "telem",
    "realidad virtual", "realidad aumentada", "videoarte", "videoinstal",
]

# TELOS is Telefónica's art+technology+culture program. It is treated as a
# Spain/institutional signal (see SPAIN_COLLECTIONS), NOT as a technology signal.
TECH_COLLECTIONS: set[str] = set()

# Artists in this collection who are Spanish or worked substantially in Spain.
# Extend freely; matching is on the catalog's "Surname, Name" form, accent-folded.
SPANISH_AUTHORS = {
    "asins", "chillida", "tapies", "gordillo", "arroyo", "fontcuberta",
    "torner", "ciria", "esclusa", "soto", "saez", "bonifacio", "fernandez",
    "canogar", "muntadas", "nunez", "sicilia", "barcelo", "oteiza", "palazuelo",
    "millares", "saura", "tharrats", "guerrero", "sempere", "equipo cronica",
    "broto", "campano", "navarro", "valdes", "genoves", "uslé", "usle",
    "perez villalta", "quejido", "alcolea", "abad", "bleda y rosa", "albacete",
    "alcain", "sanleon", "zush", "evru", "plensa", "badiola", "alvarez bravo",
}


def _is_spanish_author(author: str | None) -> bool:
    a = _norm(author)
    if not a:
        return False
    surname = a.split(",")[0].strip()
    return surname in SPANISH_AUTHORS or any(s in a for s in SPANISH_AUTHORS)


def _norm(text: str | None) -> str:
    if not text:
        return ""
    t = unicodedata.normalize("NFKD", text)
    t = "".join(c for c in t if not unicodedata.combining(c))
    return t.lower()


def _find(text: str, terms: Iterable[str]) -> list[str]:
    t = f" {_norm(text)} "
    return [term for term in terms if _norm(term) in t]


@dataclass
class FilterResult:
    num_inf: str
    title: str | None
    author: str | None
    keep: bool
    spain_signals: list[str] = field(default_factory=list)
    tech_signals: list[str] = field(default_factory=list)
    metadata_score: int = 0
    collections: list[str] = field(default_factory=list)
    reason: str = ""


def score_metadata(rec: dict) -> int:
    """Higher = richer metadata."""
    s = 0
    if rec.get("comment"):
        s += 3
    if rec.get("date"):
        s += 1
    if rec.get("measurements"):
        s += 1
    if rec.get("technique") or rec.get("material"):
        s += 1
    if len(rec.get("collections") or []) > 1:
        s += 1
    return s


def evaluate(rec: dict, min_metadata: int = 1) -> FilterResult:
    cols = [c.lower() for c in (rec.get("collections") or [])]
    text_blob = " ".join(
        str(rec.get(k) or "")
        for k in ("title", "other_titles_series", "author", "comment")
    )

    # Spain axis: text terms, Spanish author list, OR Spanish-context collection.
    spain = _find(text_blob, SPAIN_TERMS)
    for c in cols:
        if c in SPAIN_COLLECTIONS:
            spain.append(f"collection:{c}")
    if _is_spanish_author(rec.get("author")):
        spain.append("spanish-author")

    # Technology axis: must come from ACTUAL content (title/other-titles/comment/
    # technique/material), NOT from mere collection membership. TELOS membership
    # is a Spain/institutional signal, not proof a work is media/tech art.
    tech_blob = " ".join(
        str(rec.get(k) or "")
        for k in ("title", "other_titles_series", "comment", "technique", "material")
    )
    tech = _find(tech_blob, TECH_TERMS)

    meta = score_metadata(rec)

    # Keep rule: connected to Spain AND genuine technology content AND some metadata.
    keep = bool(spain) and bool(tech) and meta >= min_metadata

    reasons = []
    if not spain:
        reasons.append("no Spain signal")
    if not tech:
        reasons.append("no tech signal")
    if meta < min_metadata:
        reasons.append(f"metadata<{min_metadata}")

    return FilterResult(
        num_inf=rec.get("num_inf", ""),
        title=rec.get("title"),
        author=rec.get("author"),
        keep=keep,
        spain_signals=sorted(set(spain)),
        tech_signals=sorted(set(tech)),
        metadata_score=meta,
        collections=rec.get("collections") or [],
        reason="kept" if keep else "; ".join(reasons),
    )


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.open(encoding="utf-8")]


def run(path: Path, min_metadata: int = 1) -> list[FilterResult]:
    return [evaluate(r, min_metadata=min_metadata) for r in load(path)]


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--detail", default="data/harvest/ft_detail.jsonl")
    p.add_argument("--min-metadata", type=int, default=1)
    args = p.parse_args()

    results = run(Path(args.detail), min_metadata=args.min_metadata)
    kept = [r for r in results if r.keep]
    print(f"total={len(results)}  kept={len(kept)}  (min_metadata={args.min_metadata})")
    print("\n-- threshold sweep (min_metadata) --")
    for m in range(0, 6):
        n = sum(1 for d in load(Path(args.detail)) if evaluate(d, m).keep)
        print(f"  min_metadata={m}: kept={n}")
    print("\n-- sample kept --")
    for r in kept[:25]:
        print(f"  [{r.num_inf}] {r.author} | {(r.title or '')[:30]:30} | "
              f"spain={r.spain_signals} tech={r.tech_signals} meta={r.metadata_score}")
