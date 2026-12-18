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
    # --- Priority bioart / robotics works (web-sourced, verified) ---
    ("VIDA 15.0", "Stranger Visions"): [
        {"type": "link",
         "url": "https://deweyhagborg.com/projects/stranger-visions",
         "title": "Stranger Visions — artist's project page (statement, images, press)",
         "source": "https://deweyhagborg.com/projects/stranger-visions"},
        {"type": "link",
         "url": "https://www.newscientist.com/article/dn23950-genetic-surveillance-art-shows-your-face-from-dna/",
         "title": "“Genetic surveillance art shows your face from DNA” (New Scientist)",
         "source": "https://www.newscientist.com/article/dn23950-genetic-surveillance-art-shows-your-face-from-dna/"},
    ],
    ("VIDA 14.0", "The great work of the metal lover"): [
        {"type": "link",
         "url": "https://www.pnas.org/content/110/15/5738",
         "title": "“Golden microbial art” — PNAS (peer-reviewed article with the bioreactor image)",
         "source": "https://www.pnas.org/content/110/15/5738"},
        {"type": "link",
         "url": "https://newatlas.com/great-work-of-the-metal-lover/24510/",
         "title": "“Art and science combine to turn gold chloride into nuggets” (New Atlas)",
         "source": "https://newatlas.com/great-work-of-the-metal-lover/24510/"},
    ],
    ("VIDA 15.0", "The Center for Genomic Gastronomy"): [
        {"type": "video", "provider": "vimeo", "id": "71879398",
         "url": "https://vimeo.com/71879398",
         "embed": "https://player.vimeo.com/video/71879398",
         "title": "The Center for Genomic Gastronomy — VIDA 15.0 project documentation",
         "source": "https://vimeo.com/71879398"},
        {"type": "link",
         "url": "https://genomicgastronomy.com/about/",
         "title": "Center for Genomic Gastronomy — about (artist think tank)",
         "source": "https://genomicgastronomy.com/about/"},
    ],
    ("VIDA 15.0", "The Blind Robot"): [
        {"type": "link",
         "url": "https://vimeo.com/channels/lpdemers",
         "title": "The Blind Robot — documentation on the artist's Vimeo channel",
         "source": "https://vimeo.com/channels/lpdemers"},
        {"type": "link",
         "url": "https://www.fact.co.uk/artist/louis-phillipe-demers",
         "title": "Louis-Philippe Demers — The Blind Robot at FACT Liverpool",
         "source": "https://www.fact.co.uk/artist/louis-phillipe-demers"},
    ],
    ("VIDA 6.0", "Dog [Lab] 01"): [
        {"type": "video", "provider": "vimeo", "id": "83534348",
         "url": "https://vimeo.com/83534348",
         "embed": "https://player.vimeo.com/video/83534348",
         "title": "France Cadet — Dog[LAB] robots (documentation)",
         "source": "https://vimeo.com/83534348"},
        {"type": "link",
         "url": "https://noemalab.eu/ideas/interview/humans-animals-and-robots-interview-to-france-cadet/",
         "title": "“Humans, animals and robots” — interview with France Cadet (NOEMA)",
         "source": "https://noemalab.eu/ideas/interview/humans-animals-and-robots-interview-to-france-cadet/"},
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
