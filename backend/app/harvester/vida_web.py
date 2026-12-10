"""Harvest VIDA (Art & Artificial Life International Awards) artworks from the web.

The individual VIDA award-winning artworks are NOT catalogued as object records
in the Fundación Telefónica OPAC, so we assemble them from public sources:

- Monoskop-hosted official VIDA edition catalogue PDFs (structured: prize,
  artist, title, country, description).
- Supplementary edition data compiled from archived VIDA pages / press.

Each record is a VidaWork with provenance (source URL) so the catalogue is
auditable. This is media art tied directly to technological development
(artificial life, robotics, AI, generative/interactive systems).

Sources are attributed in `app/harvester/SOURCES.md`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import pdfplumber

# Countries as they appear (one line) in the VIDA catalogue PDFs.
COUNTRY_LINE = re.compile(
    r"^(USA|Spain|Canada|UK|United Kingdom|Great Britain|France|Germany|Italy|"
    r"Japan|Mexico|Argentina|Brazil|Peru|Netherlands|Austria|Switzerland|"
    r"Slovak Republic|Slovakia|Australia|Taiwan|Belgium|Portugal|Colombia|"
    r"Chile|El Salvador|Finland|Norway|Sweden|Denmark|Poland|Ireland|"
    r"New Zealand|China|South Korea|Korea|Greece|Russia|Turkey|Israel|India)"
    r"(\s*/\s*.+)?$"
)

PRIZE_HEADERS = {
    "FIRST PRIZE", "FIRST PRIZE EX AEQUO", "SECOND PRIZE", "THIRD PRIZE",
    "THIRD PRIZE EX AEQUO", "HONORARY MENTIONS", "HONORARY MENTION",
    "HONOURABLE MENTIONS", "INCENTIVE", "PRODUCTION INCENTIVES",
    "PRODUCTION INCENTIVE", "SPECIAL MENTIONS", "MENTIONS",
}


@dataclass
class VidaWork:
    edition: str
    year: Optional[str]
    prize: Optional[str]
    artist: str
    title: str
    country: Optional[str]
    description: str
    source_url: str
    source_name: str = "VIDA – Fundación Telefónica (via Monoskop)"
    discipline: str = "art & artificial life (media art)"
    tags: list[str] = field(default_factory=list)


_TECH_TAGS = [
    ("robot", "robotics"), ("inteligencia artificial", "artificial intelligence"),
    ("artificial intelligence", "artificial intelligence"), ("a-life", "artificial life"),
    ("artificial life", "artificial life"), ("vida artificial", "artificial life"),
    ("algorithm", "generative"), ("algoritmo", "generative"), ("generative", "generative"),
    ("genetic", "genetic algorithms"), ("cellular automat", "cellular automata"),
    ("interactive", "interactive"), ("interactiv", "interactive"),
    ("installation", "installation"), ("instalación", "installation"),
    ("software", "software art"), ("net", "net art"), ("internet", "net art"),
    ("biotech", "bioart"), ("bioart", "bioart"), ("biolog", "bioart"),
    ("sound", "sound art"), ("sonor", "sound art"), ("video", "video"),
    ("virtual", "virtual reality"), ("augmented", "augmented reality"),
    ("screensaver", "software art"), ("sensor", "sensors"),
]


def _tags_from_text(text: str) -> list[str]:
    low = text.lower()
    tags = {tag for kw, tag in _TECH_TAGS if kw in low}
    return sorted(tags)


def _clean(text: str) -> str:
    """Remove soft hyphens and normalise whitespace from PDF-extracted text."""
    return text.replace("\xad", "").replace("\u00ad", "").strip()


def parse_edition_pdf(path: Path, edition: str, year: str, source_url: str) -> list[VidaWork]:
    """Parse a VIDA edition PDF where each artwork block is:

        <PRIZE HEADER (optional)>
        <Artist name(s)>
        <Title>
        <Country>
        <description ... (until next block)>
    """
    with pdfplumber.open(path) as pdf:
        raw = "\n".join((pg.extract_text() or "") for pg in pdf.pages)

    # Drop site chrome lines.
    lines = [ln.rstrip() for ln in raw.splitlines()]
    lines = [
        ln for ln in lines
        if ln.strip()
        and "Home Entry" not in ln
        and not ln.strip().startswith("Art & Artificial Life")
        and ln.strip() not in {".", "|", ""}
    ]

    n = len(lines)

    # 1. Find all country anchor indices. Each marks the end of an artwork header
    #    block: [..., artist, title, COUNTRY]. The description follows until the
    #    next anchor's header block (anchor-2) or a prize header.
    anchors = [idx for idx in range(n) if COUNTRY_LINE.match(lines[idx].strip())]

    # 2. Precompute prize headers positions so we can label each work.
    def prize_before(idx: int) -> Optional[str]:
        label = None
        for p in range(idx, -1, -1):
            up = lines[p].strip().upper().strip(". ")
            # strip trailing "(alphabetical order)" etc.
            up = re.sub(r"\(.*?\)", "", up).strip()
            if up in PRIZE_HEADERS:
                return lines[p].strip(". ").split("(")[0].strip().title()
            if label:
                break
        return None

    works: list[VidaWork] = []
    prev_anchor = -1
    for a_i, anchor in enumerate(anchors):
        if anchor < 2:
            continue
        country = _clean(lines[anchor].strip())
        title = _clean(lines[anchor - 1].strip())
        artist = _clean(lines[anchor - 2].strip())
        # Multi-line artist names: if the line above the artist is also part of
        # the header (not the previous work's description), prepend it. We treat
        # it as artist-continuation when it is short, has no sentence-ending
        # punctuation, and sits right after the previous block.
        cand = anchor - 3
        if cand > prev_anchor and cand >= 0:
            prior = _clean(lines[cand].strip())
            if (
                prior
                and len(prior) < 60
                and not prior.endswith((".", ":"))
                and prior.upper().strip(". ") not in PRIZE_HEADERS
                and ("," in prior or "/" in prior or "&" in prior or prior.endswith(","))
            ):
                artist = f"{prior} {artist}".strip()
        # Skip if the "artist" line is clearly a description fragment (long / ends
        # with a period and is lowercase-started) — fall back to anchor-2 anyway
        # but flag by trimming obvious prize headers.
        if artist.upper().strip(". ") in PRIZE_HEADERS:
            continue

        # Description: from anchor+1 up to (next anchor - 2) or a prize header.
        if a_i + 1 < len(anchors):
            desc_end = max(anchor + 1, anchors[a_i + 1] - 2)
        else:
            desc_end = n
        desc_lines = []
        for k in range(anchor + 1, desc_end):
            s = lines[k].strip()
            if s.upper().strip(". ") in PRIZE_HEADERS:
                break
            desc_lines.append(s)
        description = _clean(" ".join(desc_lines))
        prev_anchor = anchor

        prize = prize_before(anchor - 2)
        works.append(
            VidaWork(
                edition=edition, year=year, prize=prize,
                artist=artist, title=title, country=country,
                description=description, source_url=source_url,
                tags=_tags_from_text(title + " " + description),
            )
        )
    return works
