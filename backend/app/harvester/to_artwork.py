"""Map harvested records onto the canonical Artwork schema (app.models).

This realises the full per-artwork documentation structure requested:
  ID; Title (+ alternative titles); Artist(s)/collaborators/technicians/designer/
  curator; Creation date or range; Version/edition/migration history; Country/
  place of production; Current owner/collection/holding institution; Short factual
  description; Artist statement; Curatorial/Producer statement; Rights holder and
  permitted uses.

Where a source does not document a field (e.g. migration history, which is rarely
recorded for award pieces), the field is left empty and surfaced by
Artwork.missing_fields() rather than invented.
"""

from __future__ import annotations

import re
from typing import Optional

from app.models import (
    Artwork,
    DateRange,
    Institution,
    Person,
    Rights,
    RoleType,
    Statement,
    StatementType,
    Version,
)


def _slug(*parts: str) -> str:
    text = "-".join(p for p in parts if p).lower()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text or "unknown"


# VIDA edition -> jury members (curators). Documented from the edition sources.
VIDA_JURIES: dict[str, list[str]] = {
    "VIDA 7.0": [
        "Chris Csikszentmihalyi", "Daniel García Andújar", "Rafael Lozano-Hemmer",
        "José Carlos Mariátegui", "Fiona Raby", "Nell Tenhaaf",
    ],
    "VIDA 13.2": [
        "Mónica Bello Bugallo", "Jens Hauser", "Karla Jasso",
        "Sally Jane Norman", "Simon Penny", "Nell Tenhaaf", "Francisco Serrano",
    ],
}

# Role hint keywords found inside parenthetical artist annotations.
_ROLE_HINTS = {
    RoleType.TECHNICIAN: ["program", "programming", "software", "electronic", "sound engineer",
                           "ingenier", "técnic", "tecnic", "programaci"],
    RoleType.DESIGNER: ["design", "diseñ", "disen"],
    RoleType.COLLABORATOR: ["collab", "colabor", "with", "con "],
}

_ALT_TITLE_RE = re.compile(r"\(([^)]+)\)")
_COLLECTIVE_RE = re.compile(r"^(.*?)\s*\((.+?)\)\s*$")  # "Collective (members)"


def _split_people(artist_field: str) -> tuple[list[str], Optional[str]]:
    """Return (member names, collective name if the field is 'Group (members)')."""
    collective = None
    s = artist_field.strip()
    m = _COLLECTIVE_RE.match(s)
    if m and ("/" in m.group(2) or "," in m.group(2) or " and " in m.group(2)):
        collective = m.group(1).strip()
        s = m.group(2).strip()
    # split members on / , & and " and "
    parts = re.split(r"\s*(?:/|,|&| y | and )\s*", s)
    members = [p.strip() for p in parts if p.strip()]
    return members, collective


def _parse_title(raw_title: str) -> tuple[str, list[str]]:
    """Separate the main title from alternative titles in parentheses."""
    alts = _ALT_TITLE_RE.findall(raw_title or "")
    main = _ALT_TITLE_RE.sub("", raw_title or "").strip(" -–—")
    # keep only plausible alt titles (not a stray word)
    alt_titles = [a.strip() for a in alts if len(a.strip()) > 1]
    return (main or raw_title or "Untitled"), alt_titles


def vida_to_artwork(w: dict) -> Artwork:
    edition = w.get("edition") or "VIDA"
    year = w.get("year")
    raw_title = w.get("title") or "Untitled"
    main_title, alt_titles = _parse_title(raw_title)
    art_id = _slug(edition, main_title)

    # People: artists (+ collective), collaborators, and jury curators.
    members, collective = _split_people(w.get("artist") or "")
    people: list[Person] = []
    for name in members:
        people.append(Person(id=_slug("person", name), name=name, role=RoleType.ARTIST))
    if collective:
        people.append(
            Person(
                id=_slug("group", collective),
                name=collective,
                role=RoleType.ARTIST,
                role_label="collective / group",
            )
        )
    # Collaborators extracted during merge (members of a named collective, etc.).
    for collab in w.get("collaborators") or []:
        if collab and collab not in members:
            people.append(
                Person(id=_slug("collab", collab), name=collab,
                       role=RoleType.COLLABORATOR)
            )
    for juror in VIDA_JURIES.get(edition, []):
        people.append(
            Person(
                id=_slug("curator", juror),
                name=juror,
                role=RoleType.CURATOR,
                role_label="VIDA jury",
            )
        )
    for extra_curator in w.get("curators_extra") or []:
        people.append(
            Person(id=_slug("curator", extra_curator), name=extra_curator,
                   role=RoleType.CURATOR, role_label="commission / exhibition")
        )

    # Institution: the awarding body / collection.
    institutions = [
        Institution(
            id=_slug("org", "fundacion-telefonica-vida"),
            name="Fundación Telefónica — VIDA Art & Artificial Life Awards",
            relation="awarding_body / collection",
            shareable=True,
            notes=f"Awarded in {edition}" + (f" ({year})" if year else ""),
        )
    ]

    # Statements: curatorial/producer = prize rationale + VIDA framing.
    statements: list[Statement] = []
    prize = w.get("prize")
    discipline = w.get("discipline") or "art & artificial life"
    curatorial_bits = []
    if prize:
        curatorial_bits.append(f"Awarded '{prize}' in {edition}.")
    curatorial_bits.append(
        "Recognised by the VIDA Art & Artificial Life International Awards "
        "(Fundación Telefónica, 1999–2014), which rewarded art created with "
        "artificial-life concepts and technologies."
    )
    statements.append(
        Statement(
            id=_slug("stmt", art_id, "curatorial"),
            type=StatementType.CURATORIAL,
            text=" ".join(curatorial_bits),
            author="VIDA / Fundación Telefónica",
            source=w.get("source_url"),
        )
    )
    # Artist statement: only when the source explicitly quotes the artist.
    if w.get("artist_statement"):
        statements.append(
            Statement(
                id=_slug("stmt", art_id, "artist"),
                type=StatementType.ARTIST,
                text=w["artist_statement"],
                author=collective or (members[0] if members else None),
                source="; ".join(w.get("enrichment_sources") or []) or w.get("source_url"),
            )
        )

    # Version / edition: the VIDA edition functions as the award "edition".
    versions = [
        Version(
            id=_slug("version", art_id),
            label=edition,
            edition=prize,
            date=year,
            notes="VIDA award edition in which the work was recognised.",
        )
    ]

    rights = Rights(
        id=_slug("rights", art_id),
        holder=collective or (members[0] if members else None),
        permitted_uses=(
            "Rights retained by the artist(s). Catalogue metadata compiled from "
            "public sources for research; verify permissions with the rights "
            "holder before reuse."
        ),
        notes=f"Source: {w.get('source_name')}",
    )

    tags = w.get("tags") or []
    technique = w.get("medium") or "; ".join(tags)
    # Prefer the English translation when present.
    description = w.get("description_en") or w.get("description")
    import json as _json
    extra = {
        "vida_edition": edition,
        "prize": prize or "",
        "discipline": discipline,
        "technique_tags": technique,
        "source_name": w.get("source_name") or "",
        "source_url": w.get("source_url") or "",
        "enrichment_sources": "; ".join(w.get("enrichment_sources") or []),
        "migration_history_note": "Not documented in source (award-piece record).",
        "artist_bio": w.get("artist_bio") or "",
        "artist_bio_sources": "; ".join(w.get("artist_bio_sources") or []),
        "media_json": _json.dumps(w.get("media") or [], ensure_ascii=False),
        "reading_eligible": "yes" if w.get("reading_eligible", True) else "no",
        "reading_ineligible_reason": w.get("reading_ineligible_reason", ""),
        "description_lang": w.get("description_original_lang", "en"),
        # Keep BOTH languages: original (often Spanish) and English translation.
        "description_original": w.get("description") or "",
        "description_en": w.get("description_en") or w.get("description") or "",
    }

    return Artwork(
        id=art_id,
        title=main_title,
        short_description=description,
        creation_date=DateRange(raw=year, start=year) if year else None,
        place_of_production=None,
        country=_normalise_country(w.get("country")),
        version=edition,
        edition=prize,
        people=people,
        institutions=institutions,
        statements=statements,
        versions=versions,
        migration_history=[],  # not documented in sources
        rights=rights,
        media=[],
        extra={**extra, **({"alternative_titles": "; ".join(alt_titles)} if alt_titles else {})},
    )


_COUNTRY_FIX = {
    "EEUU": "USA", "EE UU": "USA", "EE. UU.": "USA", "Estados Unidos": "USA",
    "España": "Spain", "Spain (collection context)": "Spain",
    "Canadá": "Canada", "Gran Bretaña": "United Kingdom", "UK": "United Kingdom",
    "Reino Unido": "United Kingdom", "Italia": "Italy",
    "México": "Mexico", "Perú": "Peru", "México y Canadá": "Mexico / Canada",
    "Taiwan, vive en Paris": "Taiwan (based in Paris)",
    "Corea del Sur": "South Korea", "Nueva Zelanda": "New Zealand",
    "Alemania": "Germany", "Francia": "France", "Japón": "Japan",
    "Holanda": "Netherlands", "Suiza": "Switzerland", "Noruega": "Norway",
    "Singapur": "Singapore", "Bielorrusia": "Belarus", "Polonia": "Poland",
    "Finlandia": "Finland", "Austria/Finlandia": "Austria / Finland",
}


def _normalise_country(c: Optional[str]) -> Optional[str]:
    if not c:
        return None
    return _COUNTRY_FIX.get(c.strip(), c.strip())
