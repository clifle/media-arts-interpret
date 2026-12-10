"""Harvest the full VIDA artwork corpus from the archived VIDA website.

The official VIDA site (vida.fundaciontelefonica.com) is defunct but preserved in
the Internet Archive. It has ~128 individual "project" pages, one per awarded
artwork, covering all editions. Each page documents:

    Title
    Artist(s) (Country)
    VIDA <edition> - <prize>
    Description (prose; sometimes quotes the artist)

This harvester lists the project pages via the Wayback CDX API and parses each
archived page into a VidaWork. Polite: descriptive UA, delay between requests,
resumable JSONL output.
"""

from __future__ import annotations

import html as htmllib
import json
import re
import time
from dataclasses import asdict
from pathlib import Path

import httpx

from app.harvester.vida_web import VidaWork, _clean, _tags_from_text

UA = "media-arts-interpret-research/0.1 (academic; VIDA media-art catalogue)"
CDX = "http://web.archive.org/cdx/search/cdx"

COUNTRY_PAREN = re.compile(r"^(.*?)\s*\(([^)]+)\)\s*$")
EDITION_RE = re.compile(r"VIDA\s*([0-9]+(?:\.[0-9]+)?)\s*[-–—]?\s*(.*)$", re.I)

# Spanish/English country spellings -> normalised English.
COUNTRY_FIX = {
    "eslovenia": "Slovenia", "españa": "Spain", "espana": "Spain", "spain": "Spain",
    "eeuu": "USA", "ee.uu": "USA", "estados unidos": "USA", "usa": "USA",
    "reino unido": "United Kingdom", "gran bretaña": "United Kingdom", "uk": "United Kingdom",
    "francia": "France", "alemania": "Germany", "italia": "Italy", "japón": "Japan",
    "japon": "Japan", "méxico": "Mexico", "mexico": "Mexico", "canadá": "Canada",
    "canada": "Canada", "argentina": "Argentina", "brasil": "Brazil", "perú": "Peru",
    "peru": "Peru", "países bajos": "Netherlands", "holanda": "Netherlands",
    "austria": "Austria", "suiza": "Switzerland", "australia": "Australia",
    "bélgica": "Belgium", "belgica": "Belgium", "portugal": "Portugal",
    "colombia": "Colombia", "chile": "Chile", "finlandia": "Finland",
    "noruega": "Norway", "suecia": "Sweden", "dinamarca": "Denmark",
    "polonia": "Poland", "irlanda": "Ireland", "china": "China", "taiwán": "Taiwan",
    "taiwan": "Taiwan", "corea": "South Korea", "grecia": "Greece", "rusia": "Russia",
}


def list_project_slugs(limit: int = 1000) -> list[tuple[str, str]]:
    """Return [(timestamp, slug)] for each unique archived project page."""
    with httpx.Client(headers={"User-Agent": UA}, timeout=60, follow_redirects=True) as c:
        r = c.get(CDX, params={
            "url": "vida.fundaciontelefonica.com/project/*",
            "output": "json", "collapse": "urlkey", "limit": str(limit),
            "filter": "statuscode:200",
        })
        rows = r.json()[1:]
    out: dict[str, str] = {}
    for row in rows:
        ts, orig = row[1], row[2]
        slug = re.sub(r"^https?://[^/]+/project/", "", orig).split("?")[0].strip("/").lower()
        if slug and "/" not in slug:
            out.setdefault(slug, ts)
    return sorted(out.items(), key=lambda kv: kv[1])


def _wayback_url(ts: str, slug: str) -> str:
    return f"http://web.archive.org/web/{ts}/http://vida.fundaciontelefonica.com/project/{slug}/"


def _clean_html_to_lines(html: str) -> list[str]:
    html = re.sub(r"<!-- BEGIN WAYBACK TOOLBAR INSERT -->.*?<!-- END WAYBACK TOOLBAR INSERT -->",
                  " ", html, flags=re.S)
    html = re.sub(r"<script.*?</script>", " ", html, flags=re.S)
    html = re.sub(r"<style.*?</style>", " ", html, flags=re.S)
    text = re.sub(r"<[^>]+>", "\n", html)
    text = htmllib.unescape(text)
    lines = [_clean(l) for l in text.splitlines()]
    return [l for l in lines if l]


# Navigation/chrome lines to ignore when locating the artwork block.
_NAV = {
    "VIDA", "Portada", "¿Qué es VIDA?", "15 años", "Ediciones", "Blog", "+ VIDA",
    "Talleres", "Menú contenidos", "> Volver a índice", "Anteriores", "Planeta VIDA",
    "Facebook", "Twitter", "English version", "Síguenos:", "Posted", "by", "admin",
    "Premio Pioneros_VIDA", "Convocatoria VIDA 16.0", "15 años de VIDA",
    "Concurso Internacional Arte y Vida Artificial", "Fundación Telefónica",
    "Celebración del 15º aniversario de VIDA",
}


def parse_project(slug: str, ts: str, html: str) -> VidaWork | None:
    lines = _clean_html_to_lines(html)
    # The artwork block begins after "> Volver a índice". Title is the first
    # non-nav line there; next line is "Artist (Country)"; next is "VIDA n - prize".
    # Guard: transient Wayback error pages.
    joined = " ".join(lines[:20]).lower()
    if "temporarily offline" in joined or "this page is not available" in joined:
        return None
    try:
        start = max(i for i, l in enumerate(lines) if "Volver a" in l) + 1
    except ValueError:
        return None
    block = [l for l in lines[start:] if l not in _NAV]
    if len(block) < 2:
        return None

    title = block[0]
    artist_line = block[1] if len(block) > 1 else ""
    edition_line = block[2] if len(block) > 2 else ""

    artist, country = artist_line, None
    m = COUNTRY_PAREN.match(artist_line)
    if m:
        artist = m.group(1).strip()
        country = COUNTRY_FIX.get(m.group(2).strip().lower(), m.group(2).strip())

    edition, prize, year = None, None, None
    em = EDITION_RE.search(edition_line)
    if em:
        edition = f"VIDA {em.group(1)}"
        prize = (em.group(2) or "").strip(" -–—") or None

    # Description: join the remaining prose lines (skip obvious short labels).
    desc_lines = []
    for l in block[3:]:
        if l.lower() in ("robot mendigo", "vending") and len(desc_lines) == 0:
            continue
        if "© Fundación" in l or "Data protection" in l or "Aviso legal" in l:
            break
        if len(l) < 3:
            continue
        desc_lines.append(l)
    description = _clean(" ".join(desc_lines))
    # Strip WordPress post boilerplate "Posted by <x> on <date> in |".
    description = re.sub(r"^Posted\s+by.*?\|\s*", "", description, flags=re.I).strip()
    description = description[:4000]

    if not title or not artist:
        return None

    # Artist statement: capture a quoted sentence attributed to the artist, if any.
    artist_statement = ""
    qm = re.search(r"[“\"]([^”\"]{20,400})[”\"]\s*\(" + re.escape(artist.split()[0]) + r"", description) if artist else None
    if qm:
        artist_statement = qm.group(1).strip()

    return VidaWork(
        edition=edition or "VIDA",
        year=year,
        prize=prize,
        artist=artist,
        title=title,
        country=country,
        description=description,
        source_url=_wayback_url(ts, slug),
        source_name="VIDA website (Internet Archive)",
        tags=_tags_from_text(title + " " + description),
        # stash artist statement + slug in a side channel via tags? use attr below
    ), artist_statement


def harvest(out_path: Path, delay: float = 0.4, limit: int = 1000) -> int:
    slugs = list_project_slugs(limit=limit)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out_path.exists():
        for line in out_path.open(encoding="utf-8"):
            try:
                done.add(json.loads(line)["source_url"])
            except Exception:  # noqa: BLE001
                pass
    ok = errors = 0
    with httpx.Client(headers={"User-Agent": UA}, timeout=50, follow_redirects=True) as c, \
            out_path.open("a", encoding="utf-8") as fh:
        for slug, ts in slugs:
            url = _wayback_url(ts, slug)
            if url in done:
                continue
            try:
                r = c.get(url)
                parsed = parse_project(slug, ts, r.text)
                if parsed:
                    work, stmt = parsed
                    d = asdict(work)
                    d["artist_statement"] = stmt
                    d["slug"] = slug
                    fh.write(json.dumps(d, ensure_ascii=False) + "\n")
                    fh.flush()
                    ok += 1
                else:
                    errors += 1
            except Exception as e:  # noqa: BLE001
                errors += 1
                print(f"  ! {slug}: {e}")
            if (ok + errors) % 20 == 0:
                print(f"  {ok} ok / {errors} skipped  ({slug})")
            time.sleep(delay)
    print(f"\nDone: {ok} harvested, {errors} skipped. -> {out_path}")
    return ok


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--out", default="data/vida/vida_wayback.jsonl")
    p.add_argument("--delay", type=float, default=0.4)
    p.add_argument("--limit", type=int, default=1000)
    args = p.parse_args()
    harvest(Path(args.out), delay=args.delay, limit=args.limit)
