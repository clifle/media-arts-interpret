"""Merge all VIDA sources into one deduplicated corpus and enrich fields.

Inputs:
  - data/vida/vida_works.jsonl     (PDF + Andújar + curated: editions 3,4,6,7)
  - data/vida/vida_wayback.jsonl   (archived site: editions 10-16)

Enrichment (from the text already harvested, no extra network needed):
  - collaborators: parse group/collective member lists already in `artist`.
  - artist_statement: pull a sentence explicitly attributed to the artist
    (quote followed by the artist's name, or "según el artista ...").
  - normalise edition labels (VIDA 10 -> VIDA 10.0) and years from edition.

Output: data/vida/vida_merged.jsonl
"""

from __future__ import annotations

import json
import re
from pathlib import Path

# Approximate year per VIDA edition (competition history).
EDITION_YEAR = {
    "VIDA 1.0": "1999", "VIDA 2.0": "1999", "VIDA 3.0": "2000", "VIDA 4.0": "2001",
    "VIDA 5.0": "2002", "VIDA 6.0": "2003", "VIDA 7.0": "2004", "VIDA 8.0": "2005",
    "VIDA 9.0": "2006", "VIDA 10.0": "2007", "VIDA 11.0": "2008", "VIDA 12.0": "2009",
    "VIDA 13.0": "2010", "VIDA 13.2": "2011", "VIDA 14.0": "2012", "VIDA 15.0": "2013",
    "VIDA 16.0": "2014",
}

_ARTIST_QUOTE = re.compile(r"[“\"]([^”\"]{15,500})[”\"]")
_ATTRIB = re.compile(r"(seg[uú]n (?:el|la|los|las)?\s*artistas?|en palabras del artista|"
                     r"el artista (?:afirma|explica|describe|señala|declara)|"
                     r"the artist (?:states?|says?|explains?|describes?))", re.I)


def _norm_edition(ed: str | None) -> str | None:
    if not ed:
        return ed
    m = re.match(r"VIDA\s*([0-9]+)(\.[0-9]+)?", ed.strip(), re.I)
    if not m:
        return ed.strip()
    num = m.group(1)
    frac = m.group(2) or ".0"
    return f"VIDA {num}{frac}"


def _split_collaborators(artist: str) -> tuple[str, list[str]]:
    """If the artist field is a collective with members, return (primary, members)."""
    m = re.match(r"^(.*?)\s*\(([^)]+)\)\s*$", artist or "")
    if m and any(sep in m.group(2) for sep in (",", "/", " y ", " and ", "&")):
        collective = m.group(1).strip()
        members = re.split(r"\s*(?:,|/|&| y | and )\s*", m.group(2))
        return collective, [x.strip() for x in members if x.strip()]
    # plain multi-artist
    if any(sep in (artist or "") for sep in (",", "/", "&", " y ", " and ")):
        members = re.split(r"\s*(?:,|/|&| y | and )\s*", artist)
        members = [x.strip() for x in members if x.strip()]
        return artist, members
    return artist, []


def _extract_artist_statement(description: str, artist: str) -> str:
    if not description:
        return ""
    # quote near an attribution phrase
    if _ATTRIB.search(description):
        q = _ARTIST_QUOTE.search(description)
        if q:
            return q.group(1).strip()
    # quote immediately followed by artist surname in parentheses
    if artist:
        surname = re.escape(artist.split()[-1])
        m = re.search(r"[“\"]([^”\"]{15,500})[”\"]\s*\(" + surname, description)
        if m:
            return m.group(1).strip()
    return ""


def load(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.open(encoding="utf-8")]


def _apply_enrichment(w: dict) -> dict:
    """Merge curated web-sourced enrichment onto a work, with source tracking."""
    try:
        from app.harvester.vida_enrichment_data import ENRICHMENTS
    except Exception:  # noqa: BLE001
        return w
    key = (w.get("edition"), (w.get("title") or "").strip())
    enr = ENRICHMENTS.get(key)
    if not enr:
        return w
    if enr.get("description_add"):
        base = w.get("description") or ""
        w["description"] = (base + " " + enr["description_add"]).strip()
    if enr.get("medium"):
        w["medium"] = enr["medium"]
    if enr.get("curators_add"):
        w["curators_extra"] = enr["curators_add"]
    w.setdefault("enrichment_sources", [])
    w["enrichment_sources"] = sorted(set(w["enrichment_sources"]) | set(enr.get("sources", [])))
    return w


def merge(a: Path, b: Path) -> list[dict]:
    works = load(a) + load(b)
    seen: dict[tuple, dict] = {}
    for w in works:
        w["edition"] = _norm_edition(w.get("edition"))
        if not w.get("year"):
            w["year"] = EDITION_YEAR.get(w.get("edition") or "", None)
        primary, members = _split_collaborators(w.get("artist") or "")
        # treat multiple named people as co-artists; a named collective keeps members
        w["collaborators"] = members if len(members) > 1 else []
        if not w.get("artist_statement"):
            w["artist_statement"] = _extract_artist_statement(
                w.get("description") or "", w.get("artist") or ""
            )
        w = _apply_enrichment(w)
        key = (w.get("edition"), (w.get("title") or "").strip().lower(),
               (w.get("artist") or "").strip().lower()[:20])
        # keep the record with the longer description on collision
        if key not in seen or len(w.get("description") or "") > len(seen[key].get("description") or ""):
            seen[key] = w
    return list(seen.values())


def main() -> int:
    a = Path("data/vida/vida_works.jsonl")
    b = Path("data/vida/vida_wayback.jsonl")
    merged = merge(a, b)
    out = Path("data/vida/vida_merged.jsonl")
    with out.open("w", encoding="utf-8") as fh:
        for w in merged:
            fh.write(json.dumps(w, ensure_ascii=False) + "\n")
    import collections
    print(f"Merged -> {out}: {len(merged)} works")
    print("by edition:", dict(sorted(collections.Counter(w['edition'] for w in merged).items())))
    print("with artist_statement:", sum(1 for w in merged if w.get("artist_statement")))
    print("with collaborators:", sum(1 for w in merged if w.get("collaborators")))
    print("spanish:", sum(1 for w in merged if (w.get("country") or "") in ("Spain", "España")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
