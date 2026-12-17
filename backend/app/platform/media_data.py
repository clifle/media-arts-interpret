"""Verified, sourced media for artworks (images / video / audio).

Media is only shown when it has been located on the web and its source recorded.
Each entry lists: type, an embeddable/link URL, a human title, the page it was
found on (`source`), and whether it is embeddable. Nothing appears in the UI
without a `source`.

Keyed by (edition, title); matching is accent-insensitive via media_for().
This is a curated, verified set; extend it as more works are sourced.
"""

from __future__ import annotations

import unicodedata


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).lower().strip()


# (edition, title) -> list of media dicts.
MEDIA: dict[tuple[str, str], list[dict]] = {
    ("VIDA 14.0", "May the horse live in me"): [
        {"type": "video", "provider": "vimeo", "id": "26422084",
         "url": "https://vimeo.com/26422084",
         "embed": "https://player.vimeo.com/video/26422084",
         "title": "“May the Horse Live in Me” — performance documentation",
         "source": "https://vimeo.com/26422084"},
        {"type": "image",
         "url": "https://media.wired.com/photos/59328d144cd5ce6f96c0a967/3:2/w_2560%2Cc_limit/horseblood_w.jpg",
         "title": "Marion Laval-Jeantet during the performance",
         "source": "https://www.wired.com/2011/08/horse-blood-art/"},
    ],
    ("VIDA 14.0", "Pigeon d’Or"): [
        {"type": "video", "provider": "vimeo", "id": "17574292",
         "url": "https://vimeo.com/17574292",
         "embed": "https://player.vimeo.com/video/17574292",
         "title": "Pigeon d'Or — Tuur Van Balen",
         "source": "https://vimeo.com/17574292"},
        {"type": "link",
         "url": "https://www.iconeye.com/design/ldf-tuur-van-balen-s-pigeon-d-or",
         "title": "Pigeon d'Or at the London Design Festival (Icon)",
         "source": "https://www.iconeye.com/design/ldf-tuur-van-balen-s-pigeon-d-or"},
    ],
    ("VIDA 3.0", "Autopoiesis"): [
        {"type": "link",
         "url": "https://www.kenrinaldo.com/portfolio/autopoiesis/",
         "title": "Autopoiesis — artist's project page",
         "source": "https://www.kenrinaldo.com/projects/"},
        {"type": "link",
         "url": "https://classic.rhizome.org/editorial/2006/aug/25/autopoesis/",
         "title": "Autopoiesis — Rhizome editorial",
         "source": "https://classic.rhizome.org/editorial/2006/aug/25/autopoesis/"},
    ],
    ("VIDA 7.0", "IP Poetry"): [
        {"type": "video", "provider": "vimeo", "id": "69752501",
         "url": "https://vimeo.com/69752501",
         "embed": "https://player.vimeo.com/video/69752501",
         "title": "IP Poetry — Gustavo Romano (documentation)",
         "source": "https://vimeo.com/69752501"},
    ],
    ("VIDA 7.0", "Universal Whistling Machine"): [
        {"type": "link",
         "url": "https://realtechsupport.org/pdf/Leonardo2005.pdf",
         "title": "“Experiments with Whistling Machines” — Böhlen & Rinker (Leonardo, 2005)",
         "source": "https://realtechsupport.org/pdf/Leonardo2005.pdf"},
    ],
}


def media_for(edition: str, title: str, artist: str = "") -> list[dict]:
    want_t = _norm(title)
    for (ed, t), items in MEDIA.items():
        if ed == edition and _norm(t) == want_t:
            return items
    # also match title alone (edition labels vary across sources)
    for (ed, t), items in MEDIA.items():
        if _norm(t) == want_t:
            return items
    return []
