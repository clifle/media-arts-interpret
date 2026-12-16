"""Per-work enrichment: translate descriptions to English, separate the artist
bio from the work description, attach verified media, and mark reading-eligibility.

- Translation: Spanish -> English via a public endpoint, cached to a committed
  file so the result is reproducible and no network is needed at build time.
- Bio vs description: the work description comes from the VIDA sources; the artist
  bio comes from app/platform/context_data.py (web-sourced, attributed). They are
  kept as separate fields so the UI can show them apart.
- Media: verified image/video/audio links discovered on the web, each with a
  source URL (see media_data.py). Nothing is shown without a source.
- Reading-eligibility: a work gets a full critical reading only when it has
  enough data (a substantive description + artist + date/country).

Produces data/deploy/works_enriched.jsonl consumed by the static export.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

import httpx

_BACKEND_ROOT = Path(__file__).resolve().parents[2]
_CACHE = _BACKEND_ROOT / "data/deploy/translations.json"
UA = "media-arts-interpret-research/0.1 (academic)"


def _load_cache() -> dict:
    if _CACHE.exists():
        return json.loads(_CACHE.read_text(encoding="utf-8"))
    return {}


def _save_cache(cache: dict) -> None:
    _CACHE.parent.mkdir(parents=True, exist_ok=True)
    _CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=0), encoding="utf-8")


_ES_MARKERS = (" el ", " la ", " los ", " las ", " que ", " una ", " con ",
               " para ", " través", " obra", " artista", " el artista")


def looks_spanish(text: str) -> bool:
    t = f" {(text or '').lower()} "
    return sum(1 for m in _ES_MARKERS if m in t) >= 3


def translate(text: str, cache: dict, delay: float = 0.25) -> str:
    if not text or not looks_spanish(text):
        return text
    key = text[:4000]
    if key in cache:
        return cache[key]
    try:
        # the endpoint truncates long inputs; chunk by sentence groups.
        out_parts = []
        chunks = _chunk(text, 1400)
        for ch in chunks:
            r = httpx.get("https://translate.googleapis.com/translate_a/single",
                          params={"client": "gtx", "sl": "es", "tl": "en", "dt": "t", "q": ch},
                          headers={"User-Agent": UA}, timeout=25)
            data = r.json()
            out_parts.append("".join(seg[0] for seg in data[0] if seg and seg[0]))
            time.sleep(delay)
        result = " ".join(out_parts).strip()
        cache[key] = result
        return result
    except Exception:  # noqa: BLE001
        return text  # fall back to original if translation fails


def _chunk(text: str, size: int) -> list[str]:
    if len(text) <= size:
        return [text]
    parts, cur = [], ""
    for sent in re.split(r"(?<=[.!?])\s+", text):
        if len(cur) + len(sent) > size and cur:
            parts.append(cur)
            cur = sent
        else:
            cur = (cur + " " + sent).strip()
    if cur:
        parts.append(cur)
    return parts


def reading_eligible(work: dict) -> tuple[bool, str]:
    """A critical reading needs enough to interpret: a substantive description
    plus artist and (date or country)."""
    desc = work.get("description_en") or work.get("description") or ""
    reasons = []
    if len(desc) < 120:
        reasons.append("no substantive description")
    if not work.get("artist"):
        reasons.append("no artist")
    if not (work.get("year") or work.get("country")):
        reasons.append("no date or place")
    return (not reasons, "; ".join(reasons))


def enrich(vida_path: Path, out_path: Path, delay: float = 0.25) -> int:
    from app.platform.context_data import artist_context_for
    from app.platform.media_data import media_for

    cache = _load_cache()
    rows = [json.loads(line) for line in vida_path.open(encoding="utf-8")]
    out = []
    for i, w in enumerate(rows):
        w["description_en"] = translate(w.get("description") or "", cache, delay)
        w["description_original_lang"] = "es" if looks_spanish(w.get("description") or "") else "en"
        # artist bio (separate from the work description)
        bio = artist_context_for(w.get("artist") or "")
        w["artist_bio"] = bio["text"] if bio else ""
        w["artist_bio_sources"] = bio["sources"] if bio else []
        # media (verified, sourced)
        w["media"] = media_for(w.get("edition", ""), w.get("title", ""), w.get("artist", ""))
        # reading eligibility
        ok, why = reading_eligible(w)
        w["reading_eligible"] = ok
        w["reading_ineligible_reason"] = why
        out.append(w)
        if (i + 1) % 25 == 0:
            print(f"  enriched {i + 1}/{len(rows)}")
            _save_cache(cache)
    _save_cache(cache)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as fh:
        for w in out:
            fh.write(json.dumps(w, ensure_ascii=False) + "\n")
    elig = sum(1 for w in out if w["reading_eligible"])
    translated = sum(1 for w in out if w["description_original_lang"] == "es")
    print(f"Wrote {len(out)} -> {out_path}")
    print(f"  translated to English: {translated}")
    print(f"  reading-eligible: {elig}/{len(out)}")
    print(f"  with media: {sum(1 for w in out if w['media'])}")
    return len(out)


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--vida", default="data/vida/vida_merged.jsonl")
    p.add_argument("--out", default="data/deploy/works_enriched.jsonl")
    p.add_argument("--delay", type=float, default=0.25)
    args = p.parse_args()
    enrich(Path(args.vida), Path(args.out), delay=args.delay)
