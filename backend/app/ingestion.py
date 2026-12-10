"""Excel ingestion: map a spreadsheet into the canonical :mod:`app.models` dataset.

The mapping is driven by ``column_mapping.yaml`` so that new/renamed columns are
handled by editing config, not code. One row is treated as one artwork by default.

Design choices:
- Nothing is discarded: unmapped columns land in ``Artwork.extra``.
- Missing data is tolerated; completeness is reported, not enforced.
- IDs are stable slugs so re-ingesting the same file yields the same graph.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from app.models import (
    Artwork,
    DateRange,
    Dataset,
    Institution,
    Media,
    MediaType,
    MigrationEvent,
    Person,
    Rights,
    RoleType,
    Statement,
    StatementType,
    Version,
)

_MAPPING_PATH = Path(__file__).parent / "column_mapping.yaml"
_URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
_ROLE_PAREN_RE = re.compile(r"^(?P<name>.*?)\s*\((?P<role>[^)]+)\)\s*$")


def _slug(*parts: str) -> str:
    text = "-".join(p for p in parts if p).lower()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text or "unknown"


def load_mapping(path: Path | None = None) -> dict[str, Any]:
    with open(path or _MAPPING_PATH, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _norm(header: Any) -> str:
    return str(header).strip().lower()


def _build_lookup(section: dict[str, list[str]]) -> dict[str, str]:
    """Map every alias -> canonical key, for one mapping section."""
    lookup: dict[str, str] = {}
    for canonical, aliases in section.items():
        for alias in aliases:
            lookup[_norm(alias)] = canonical
    return lookup


class ExcelIngestor:
    def __init__(self, mapping: dict[str, Any] | None = None):
        self.mapping = mapping or load_mapping()
        s = self.mapping.get("settings", {})
        self.delimiters: list[str] = s.get("multi_value_delimiters", [";", "|", "\n"])
        self.role_in_parens: bool = s.get("role_in_parentheses", True)

        self._scalars = _build_lookup(self.mapping.get("scalars", {}))
        self._people = _build_lookup(self.mapping.get("people", {}))
        self._institutions = _build_lookup(self.mapping.get("institutions", {}))
        self._statements = _build_lookup(self.mapping.get("statements", {}))
        self._rights = _build_lookup(self.mapping.get("rights", {}))
        self._history = _build_lookup(self.mapping.get("history", {}))
        self._media = _build_lookup(self.mapping.get("media", {}))

    # -- value helpers -----------------------------------------------------

    def _split(self, value: str) -> list[str]:
        parts = [value]
        for delim in self.delimiters:
            parts = [seg for chunk in parts for seg in chunk.split(delim)]
        return [p.strip() for p in parts if p and p.strip()]

    @staticmethod
    def _cell(row: pd.Series, col: Any) -> str:
        val = row.get(col)
        if val is None or (isinstance(val, float) and pd.isna(val)):
            return ""
        return str(val).strip()

    def _parse_person(self, raw: str, default_role: RoleType) -> Person:
        name, role, role_label = raw, default_role, None
        if self.role_in_parens:
            m = _ROLE_PAREN_RE.match(raw)
            if m:
                name = m.group("name").strip()
                role_label = m.group("role").strip()
                role = self._role_from_label(role_label, default_role)
        return Person(
            id=_slug("person", name), name=name, role=role, role_label=role_label
        )

    @staticmethod
    def _role_from_label(label: str, default: RoleType) -> RoleType:
        label = label.lower()
        for role in RoleType:
            if role.value in label:
                return role
        return default

    @staticmethod
    def _media_type(canonical: str, url: str) -> MediaType:
        try:
            return MediaType(canonical)
        except ValueError:
            pass
        lower = url.lower()
        if any(lower.endswith(e) for e in (".mp4", ".mov", ".webm", ".avi")):
            return MediaType.VIDEO
        if any(lower.endswith(e) for e in (".mp3", ".wav", ".flac", ".ogg")):
            return MediaType.AUDIO
        if any(lower.endswith(e) for e in (".pdf", ".doc", ".docx", ".txt")):
            return MediaType.DOCUMENT
        if any(lower.endswith(e) for e in (".jpg", ".jpeg", ".png", ".gif")):
            return MediaType.IMAGE
        return MediaType.LINK

    # -- date parsing ------------------------------------------------------

    @staticmethod
    def _parse_date(raw: str) -> DateRange:
        if not raw:
            return DateRange()
        # range like "1998-2001" or "1998–2001"
        m = re.match(r"^\s*(\d{3,4})\s*[-–]\s*(\d{3,4})\s*$", raw)
        if m:
            return DateRange(raw=raw, start=m.group(1), end=m.group(2))
        y = re.search(r"\d{4}", raw)
        return DateRange(raw=raw, start=y.group(0) if y else None)

    # -- history parsing ---------------------------------------------------

    def _parse_migration(self, raw: str) -> list[MigrationEvent]:
        events: list[MigrationEvent] = []
        for i, seg in enumerate(self._split(raw)):
            # Try "from -> to" or "from > to"
            m = re.match(r"^(?P<frm>.*?)\s*(?:->|>|→|to)\s*(?P<to>.*)$", seg)
            frm = m.group("frm").strip() if m else None
            to = m.group("to").strip() if m else None
            events.append(
                MigrationEvent(
                    id=_slug("migration", str(i), seg[:20]),
                    order=i,
                    from_version=frm,
                    to_version=to,
                    description=seg,
                )
            )
        return events

    # -- row -> Artwork ----------------------------------------------------

    def _row_to_artwork(self, row: pd.Series, headers: dict[str, Any]) -> Artwork:
        scalars: dict[str, str] = {}
        people: list[Person] = []
        institutions: list[Institution] = []
        statements: list[Statement] = []
        versions: list[Version] = []
        migration: list[MigrationEvent] = []
        media: list[Media] = []
        rights = Rights(id="")
        has_rights = False
        extra: dict[str, str] = {}

        for norm_header, original in headers.items():
            value = self._cell(row, original)
            if not value:
                continue

            if norm_header in self._scalars:
                scalars[self._scalars[norm_header]] = value
            elif norm_header in self._people:
                role = RoleType(self._people[norm_header])
                people.extend(self._parse_person(v, role) for v in self._split(value))
            elif norm_header in self._institutions:
                relation = self._institutions[norm_header]
                for v in self._split(value):
                    institutions.append(
                        Institution(id=_slug("org", v), name=v, relation=relation)
                    )
            elif norm_header in self._statements:
                stype = StatementType(self._statements[norm_header])
                statements.append(
                    Statement(id=_slug("stmt", stype.value), type=stype, text=value)
                )
            elif norm_header in self._rights:
                has_rights = True
                field = self._rights[norm_header]
                setattr(rights, field, value)
            elif norm_header in self._history:
                if self._history[norm_header] == "migration_history":
                    migration.extend(self._parse_migration(value))
                else:
                    for i, v in enumerate(self._split(value)):
                        versions.append(
                            Version(id=_slug("version", str(i), v[:20]), label=v)
                        )
            elif norm_header in self._media:
                mtype_key = self._media[norm_header]
                for v in self._split(value):
                    url = v if _URL_RE.match(v) else None
                    media.append(
                        Media(
                            id=_slug("media", mtype_key, v[:24]),
                            type=self._media_type(mtype_key, v),
                            url=url,
                            title=None if url else v,
                        )
                    )
            else:
                extra[str(original)] = value

        title = scalars.get("title") or f"Untitled ({_slug(*extra.values())[:12]})"
        art_id = _slug("artwork", title)
        if has_rights:
            rights.id = _slug("rights", art_id)

        return Artwork(
            id=art_id,
            title=title,
            short_description=scalars.get("short_description"),
            creation_date=self._parse_date(scalars.get("creation_date", "")),
            place_of_production=scalars.get("place_of_production"),
            country=scalars.get("country"),
            version=scalars.get("version"),
            edition=scalars.get("edition"),
            people=people,
            institutions=institutions,
            statements=statements,
            versions=versions,
            migration_history=migration,
            rights=rights if has_rights else None,
            media=media,
            extra=extra,
        )

    # -- public API --------------------------------------------------------

    def ingest_dataframe(self, df: pd.DataFrame, source: str | None = None) -> Dataset:
        headers = {_norm(c): c for c in df.columns}
        artworks = [self._row_to_artwork(row, headers) for _, row in df.iterrows()]
        return Dataset(source_file=source, artworks=artworks)

    def ingest_excel(self, path: str | Path, sheet: int | str = 0) -> Dataset:
        df = pd.read_excel(path, sheet_name=sheet, dtype=object)
        return self.ingest_dataframe(df, source=str(Path(path).name))


def ingest_excel(path: str | Path, sheet: int | str = 0) -> Dataset:
    """Convenience wrapper using the default column mapping."""
    return ExcelIngestor().ingest_excel(path, sheet=sheet)
