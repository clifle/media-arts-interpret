"""Download the archived VIDA images locally so the site serves them itself.

Hotlinking web.archive.org image URLs fails in practice: the Wayback Machine
rate-limits and returns 429/503 for asset hotlinks, so the images never render
in the browser. Instead we download each image once (slowly, with backoff) and
save it under frontend/public/img/, then rewrite vida_images.json to point at
the local, same-origin path. GitHub Pages then serves them reliably.

Input:  data/deploy/vida_images.json  (archive URLs, from vida_images.py)
Output: frontend/public/img/<hash>.jpg  +  data/deploy/vida_images_local.json
        { "<edition>||<title>": {images:[{local, source, archive}], source} }
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import httpx

_ROOT = Path(__file__).resolve().parents[2]            # backend/
_SRC = _ROOT / "data/deploy/vida_images.json"
_OUT = _ROOT / "data/deploy/vida_images_local.json"
_IMG_DIR = _ROOT.parent / "frontend/public/img"         # repo/frontend/public/img
UA = "Mozilla/5.0 (media-arts-interpret research)"


def _name_for(url: str) -> str:
    h = hashlib.sha1(url.encode("utf-8")).hexdigest()[:16]
    ext = ".jpg"
    low = url.lower()
    for e in (".png", ".jpeg", ".jpg", ".gif", ".webp"):
        if e in low:
            ext = ".jpg" if e == ".jpeg" else e
            break
    return f"{h}{ext}"


def _get(client: httpx.Client, url: str, tries: int = 6) -> bytes | None:
    delay = 2.0
    for _ in range(tries):
        try:
            r = client.get(url)
            if r.status_code == 200 and r.headers.get("content-type", "").startswith("image/"):
                return r.content
            if r.status_code in (429, 503):
                time.sleep(delay)
                delay = min(delay * 1.7, 20)
                continue
            return None  # 404 etc. — not retryable
        except Exception:  # noqa: BLE001
            time.sleep(delay)
            delay = min(delay * 1.7, 20)
    return None


def run() -> None:
    src = json.loads(_SRC.read_text(encoding="utf-8"))
    _IMG_DIR.mkdir(parents=True, exist_ok=True)
    out: dict = {}
    if _OUT.exists():
        out = json.loads(_OUT.read_text(encoding="utf-8"))

    # Prioritise the FIRST image of each work (the card cover / detail hero) so
    # every record gets a working image first; extra gallery images come after.
    first_pass = [(k, [v["images"][0]], v) for k, v in src.items() if v["images"]]
    rest_pass = [(k, v["images"][1:], v) for k, v in src.items() if len(v["images"]) > 1]
    plan = first_pass + rest_pass

    total_imgs = sum(len(v["images"]) for v in src.values())
    done = 0
    saved = 0
    with httpx.Client(follow_redirects=True, timeout=60,
                      headers={"User-Agent": UA}) as c:
        for key, img_urls, entry in plan:
            existing = out.get(key, {}).get("images", [])
            have_urls = {i["archive"] for i in existing}
            locals_ = list(existing)
            for url in img_urls:
                if url in have_urls:
                    done += 1
                    continue
                fname = _name_for(url)
                fpath = _IMG_DIR / fname
                if fpath.exists() and fpath.stat().st_size > 1000:
                    locals_.append({"local": f"img/{fname}", "source": entry["source"],
                                    "archive": url})
                    done += 1
                    continue
                data = _get(c, url)
                done += 1
                if data:
                    fpath.write_bytes(data)
                    locals_.append({"local": f"img/{fname}", "source": entry["source"],
                                    "archive": url})
                    saved += 1
                time.sleep(0.5)
                if done % 10 == 0:
                    print(f"  {done}/{total_imgs} processed, {saved} newly saved", flush=True)
            # keep order stable and dedupe
            seen = set()
            uniq = []
            for i in locals_:
                if i["archive"] not in seen:
                    seen.add(i["archive"])
                    uniq.append(i)
            if uniq:
                out[key] = {"images": uniq, "source": entry["source"]}
            _OUT.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(f"Done: {len(out)} works, {saved} images newly saved, "
          f"{len(list(_IMG_DIR.glob('*')))} files in {_IMG_DIR}")


if __name__ == "__main__":
    run()
