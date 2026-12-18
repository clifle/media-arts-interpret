"""Extract real artwork images from the archived VIDA project pages (Wayback).

Each archived project page carries the work's own images (wp-content uploads),
rewritten by the Wayback Machine to stable `...im_/<original>` URLs. We collect
them per work (keyed by edition+title) so the catalogue can show a real image for
each VIDA work, with the Wayback page as the source.

Output: data/deploy/vida_images.json  { "<edition>||<title>": {images:[...], source} }
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

import httpx

_ROOT = Path(__file__).resolve().parents[2]
WAYBACK = _ROOT / "data/vida/vida_wayback.jsonl"
OUT = _ROOT / "data/deploy/vida_images.json"
UA = "media-arts-interpret-research/0.1 (academic)"

_IMG = re.compile(r'<img[^>]+src="([^"]+)"', re.I)
_SKIP = (
    "logo",
    "icon",
    "avatar",
    "spinner",
    "njs.gif",
    "blank",
    "pixel",
    "loader",
    "banner",
    "/files/",
    "sprite",
    "placeholder",
)
_ARCHIVE = "https://web.archive.org"


def _normalise(u: str) -> str:
    if u.startswith("//"):
        u = "https:" + u
    elif u.startswith("/web/"):
        u = _ARCHIVE + u
    elif u.startswith("http://web.archive.org"):
        u = "https://" + u[len("http://") :]
    return u


def extract_images(html: str) -> list[str]:
    out = []
    for u in _IMG.findall(html):
        if "im_/" not in u and "wp-content" not in u:
            continue
        if any(s in u.lower() for s in _SKIP):
            continue
        # keep only real artwork uploads (wp-content), skip theme/brand assets
        if "wp-content/uploads" not in u:
            continue
        u = _normalise(u)
        if u not in out:
            out.append(u)
    return out[:4]


def run(delay: float = 0.3, limit: int = 1000) -> int:
    rows = [json.loads(line) for line in WAYBACK.open(encoding="utf-8")]
    result: dict = {}
    if OUT.exists():
        result = json.loads(OUT.read_text(encoding="utf-8"))
    ok = 0
    with httpx.Client(headers={"User-Agent": UA}, timeout=45, follow_redirects=True) as c:
        for i, r in enumerate(rows[:limit]):
            key = f"{r['edition']}||{r['title']}"
            if key in result:
                continue
            try:
                html = c.get(r["source_url"]).text
                imgs = extract_images(html)
                if imgs:
                    result[key] = {"images": imgs, "source": r["source_url"]}
                    ok += 1
            except Exception as e:  # noqa: BLE001
                print(f"  ! {r['title']}: {e}")
            if (i + 1) % 20 == 0:
                print(f"  {i + 1}/{len(rows)} ({ok} with images)")
                OUT.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
            time.sleep(delay)
    OUT.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {OUT}: {len(result)} works with images")
    return len(result)


if __name__ == "__main__":
    run()
