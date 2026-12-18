"""Curated, verified representative images for robotics/bioart works whose VIDA
project pages were never archived (early editions 3, 4, 6, 7) or were missed.

Each image URL has been checked to (a) return a real image and (b) come from the
work's own project page / the artist's official site / the archived VIDA page —
so it genuinely depicts the artwork, not a keyword look-alike. Images are
downloaded locally (same-origin, reliable) and merged into vida_images_local.json
keyed by title, so the catalogue shows a representative image instead of a plain
colour cover for these works.

Run:  python -m app.harvester.curated_images
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import httpx

_ROOT = Path(__file__).resolve().parents[2]
_LOCAL = _ROOT / "data/deploy/vida_images_local.json"
_IMG_DIR = _ROOT.parent / "frontend/public/img"
UA = "Mozilla/5.0 (media-arts-interpret research)"

# title -> {source: <human/landing page>, images: [<direct image url>, ...]}
CURATED: dict[str, dict] = {
    "Autopoiesis": {
        "source": "https://www.kenrinaldo.com/portfolio/autopoiesis/",
        "images": [
            "https://www.kenrinaldo.com/wp-content/uploads/2015/06/autopo_red_arm_projection-424x450.jpg",
            "https://www.kenrinaldo.com/wp-content/uploads/2015/06/Autopoiesis-Children2-491x450.jpg",
        ],
    },
    "IP Poetry": {
        "source": "https://ip-poetry.findelmundo.com.ar/",
        "images": [
            "https://ip-poetry.findelmundo.com.ar/grafica/01.jpg",
            "https://ip-poetry.findelmundo.com.ar/grafica/05.jpg",
        ],
    },
    # Pixel Bite does have an archived VIDA page; grab its real uploads directly.
    "Pixel Bite": {
        "source": "http://web.archive.org/web/20140723151711/http://vida.fundaciontelefonica.com/project/pixel-bite/",
        "images": [
            "https://web.archive.org/web/20140723151711im_/http://vida.fundaciontelefonica.com/wp-content/uploads/2012/11/pixel1.jpg",
            "https://web.archive.org/web/20140723151711im_/http://vida.fundaciontelefonica.com/wp-content/uploads/2012/11/pixel2.jpg",
        ],
    },
}


def _name_for(url: str) -> str:
    h = hashlib.sha1(url.encode("utf-8")).hexdigest()[:16]
    low = url.lower()
    ext = ".jpg"
    for e in (".png", ".jpeg", ".jpg", ".gif", ".webp"):
        if e in low:
            ext = ".jpg" if e == ".jpeg" else e
            break
    return f"{h}{ext}"


def _get(c: httpx.Client, url: str, tries: int = 6) -> bytes | None:
    delay = 2.0
    for _ in range(tries):
        try:
            r = c.get(url)
            if r.status_code == 200 and r.headers.get("content-type", "").startswith("image/"):
                return r.content
            if r.status_code in (429, 503):
                time.sleep(delay)
                delay = min(delay * 1.7, 20)
                continue
            return None
        except Exception:  # noqa: BLE001
            time.sleep(delay)
            delay = min(delay * 1.7, 20)
    return None


def run() -> None:
    _IMG_DIR.mkdir(parents=True, exist_ok=True)
    local = json.loads(_LOCAL.read_text(encoding="utf-8")) if _LOCAL.exists() else {}
    saved = 0
    with httpx.Client(follow_redirects=True, timeout=60, headers={"User-Agent": UA}) as c:
        for title, entry in CURATED.items():
            key = f"CURATED||{title}"
            locals_ = []
            for url in entry["images"]:
                fname = _name_for(url)
                fpath = _IMG_DIR / fname
                if fpath.exists() and fpath.stat().st_size > 1000:
                    locals_.append({"local": f"img/{fname}", "source": entry["source"], "archive": url})
                    continue
                data = _get(c, url)
                if data:
                    fpath.write_bytes(data)
                    saved += 1
                    locals_.append({"local": f"img/{fname}", "source": entry["source"], "archive": url})
                    print(f"  saved {title}: {fname}")
                else:
                    print(f"  ! FAILED {title}: {url}")
                time.sleep(0.5)
            if locals_:
                local[key] = {"images": locals_, "source": entry["source"]}
    _LOCAL.write_text(json.dumps(local, ensure_ascii=False), encoding="utf-8")
    print(f"Done: {saved} curated images saved; manifest now has {len(local)} works.")


if __name__ == "__main__":
    run()
