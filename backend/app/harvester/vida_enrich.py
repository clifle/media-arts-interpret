"""Enrich selected VIDA works with extra documentation from the web.

For a bounded, high-value subset (Spanish works and first/second-prize winners),
fetch supplementary context from public pages (artist sites, Wikipedia, press)
to populate fields the VIDA sources leave empty: a fuller description, an artist
statement where the artist is quoted, and medium/material hints.

Polite and bounded: a capped number of enrichments, descriptive UA, delay, and
every enrichment records the `enrichment_sources` it used.

Usage:
    python -m app.harvester.vida_enrich \
        --in data/vida/vida_merged.jsonl \
        --out data/vida/vida_enriched.jsonl --max 60
"""

from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

import httpx

UA = "media-arts-interpret-research/0.1 (academic; VIDA media-art catalogue)"

# Lightweight DuckDuckGo HTML endpoint for discovery (no API key).
DDG = "https://duckduckgo.com/html/"


def _priority(w: dict) -> int:
    """Higher = enrich first."""
    score = 0
    if (w.get("country") or "") in ("Spain", "España"):
        score += 3
    prize = (w.get("prize") or "").lower()
    if "primer" in prize or "first" in prize:
        score += 3
    elif "segundo" in prize or "second" in prize:
        score += 2
    if not w.get("artist_statement"):
        score += 1
    return score


def _search(client: httpx.Client, query: str) -> list[str]:
    try:
        r = client.get(DDG, params={"q": query}, timeout=25)
        urls = re.findall(r'href="(https?://[^"]+)"', r.text)
        # DDG wraps links; extract real targets
        out = []
        for u in urls:
            m = re.search(r"uddg=([^&]+)", u)
            if m:
                import urllib.parse
                out.append(urllib.parse.unquote(m.group(1)))
            elif u.startswith("http") and "duckduckgo" not in u:
                out.append(u)
        # dedupe, drop junk
        seen, clean = set(), []
        for u in out:
            if u in seen:
                continue
            seen.add(u)
            if any(bad in u for bad in ("duckduckgo", "google", "/ads", "facebook.com", "twitter.com")):
                continue
            clean.append(u)
        return clean[:5]
    except Exception:  # noqa: BLE001
        return []


def _fetch_text(client: httpx.Client, url: str) -> str:
    try:
        r = client.get(url, timeout=25, follow_redirects=True)
        if "text/html" not in r.headers.get("content-type", "") and "text" not in r.headers.get("content-type", ""):
            return ""
        html = re.sub(r"<script.*?</script>", " ", r.text, flags=re.S)
        html = re.sub(r"<style.*?</style>", " ", html, flags=re.S)
        import html as hl
        text = hl.unescape(re.sub(r"<[^>]+>", " ", html))
        return re.sub(r"\s+", " ", text)
    except Exception:  # noqa: BLE001
        return ""


_QUOTE = re.compile(r"[“\"]([^”\"]{25,500})[”\"]")


def enrich_one(client: httpx.Client, w: dict) -> dict:
    artist = w.get("artist") or ""
    title = w.get("title") or ""
    sources: list[str] = []
    # Discover pages about this specific work.
    urls = _search(client, f'"{title}" {artist} artwork')
    extra_desc_parts: list[str] = []
    statement = w.get("artist_statement") or ""
    for url in urls[:3]:
        text = _fetch_text(client, url)
        if not text or title.lower() not in text.lower():
            continue
        sources.append(url)
        # extract a window around the title as supplementary description
        idx = text.lower().find(title.lower())
        window = text[max(0, idx - 100): idx + 700]
        extra_desc_parts.append(window.strip())
        # artist statement: a quote near the artist's surname
        if not statement and artist:
            surname = re.escape(artist.split()[-1])
            m = re.search(r"[“\"]([^”\"]{25,500})[”\"][^.]{0,40}" + surname, text)
            if not m:
                m = re.search(surname + r"[^.]{0,40}[:,]\s*[“\"]([^”\"]{25,500})[”\"]", text)
            if m:
                statement = m.group(1).strip()
        time.sleep(0.3)
    if extra_desc_parts:
        w["enrichment_text"] = " […] ".join(extra_desc_parts)[:3000]
    if statement:
        w["artist_statement"] = statement
    w["enrichment_sources"] = sources
    return w


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="app.harvester.vida_enrich")
    p.add_argument("--in", dest="inp", default="data/vida/vida_merged.jsonl")
    p.add_argument("--out", default="data/vida/vida_enriched.jsonl")
    p.add_argument("--max", type=int, default=60)
    p.add_argument("--delay", type=float, default=0.6)
    args = p.parse_args(argv)

    works = [json.loads(line) for line in Path(args.inp).open(encoding="utf-8")]
    out_path = Path(args.out)
    done = set()
    if out_path.exists():
        for line in out_path.open(encoding="utf-8"):
            try:
                d = json.loads(line)
                done.add((d.get("edition"), d.get("title")))
            except Exception:  # noqa: BLE001
                pass

    order = sorted(range(len(works)), key=lambda i: _priority(works[i]), reverse=True)
    enriched_count = 0
    with httpx.Client(headers={"User-Agent": UA}, follow_redirects=True) as client, \
            out_path.open("a", encoding="utf-8") as fh:
        for rank, i in enumerate(order):
            w = works[i]
            key = (w.get("edition"), w.get("title"))
            if key in done:
                continue
            if enriched_count < args.max:
                w = enrich_one(client, w)
                enriched_count += 1
                if enriched_count % 10 == 0:
                    print(f"  enriched {enriched_count}/{args.max}")
                time.sleep(args.delay)
            fh.write(json.dumps(w, ensure_ascii=False) + "\n")
            fh.flush()
    print(f"\nDone. Enriched {enriched_count} works -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
