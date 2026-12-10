"""Canonical data model for the media-art knowledge graph.

These Pydantic models are the normalized target that Excel rows are mapped into.
They encode the documentation fields the platform must capture:

- Artist(s), collaborators, technicians, designers, curators (role on the edge)
- Creation date or date range
- Version, edition, and migration history
- Country / place of production
- Current owner / collection / holding institution
- Short factual description
- Artist statement
- Curatorial / producer statement
- Rights holder and permitted uses

Everything is deliberately permissive (most fields optional) because real-world
documentation is incomplete. Validation flags gaps rather than rejecting records.
"""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class RoleType(str, Enum):
    """How a person is related to an artwork. Stored on the PERSON->ARTWORK edge."""

    ARTIST = "artist"
    COLLABORATOR = "collaborator"
    TECHNICIAN = "technician"
    DESIGNER = "designer"
    CURATOR = "curator"
    PRODUCER = "producer"
    OTHER = "other"


class StatementType(str, Enum):
    ARTIST = "artist"
    CURATORIAL = "curatorial"
    PRODUCER = "producer"


class MediaType(str, Enum):
    DOCUMENT = "document"
    VIDEO = "video"
    AUDIO = "audio"
    IMAGE = "image"
    LINK = "link"
    OTHER = "other"


class EntityType(str, Enum):
    ARTWORK = "Artwork"
    PERSON = "Person"
    INSTITUTION = "Institution"
    STATEMENT = "Statement"
    VERSION = "Version"
    MIGRATION_EVENT = "MigrationEvent"
    RIGHTS = "Rights"
    MEDIA = "Media"
    PLACE = "Place"


class DateRange(BaseModel):
    """A creation date or date range. `raw` preserves the original cell text."""

    raw: Optional[str] = None
    start: Optional[str] = None  # ISO-ish string; kept as str to allow "1998", "c.2001"
    end: Optional[str] = None


class Person(BaseModel):
    id: str
    name: str
    role: RoleType = RoleType.OTHER
    # Free-text role label as written in the source, when it does not map cleanly.
    role_label: Optional[str] = None
    notes: Optional[str] = None


class Institution(BaseModel):
    id: str
    name: str
    # "owner", "collection", "holding_institution", "producer_org", ...
    relation: str = "holding_institution"
    shareable: bool = True
    notes: Optional[str] = None


class Statement(BaseModel):
    id: str
    type: StatementType
    text: str
    author: Optional[str] = None
    source: Optional[str] = None


class MigrationEvent(BaseModel):
    id: str
    order: int = 0
    date: Optional[str] = None
    from_version: Optional[str] = None
    to_version: Optional[str] = None
    description: Optional[str] = None


class Version(BaseModel):
    id: str
    label: str
    edition: Optional[str] = None
    date: Optional[str] = None
    notes: Optional[str] = None


class Rights(BaseModel):
    id: str
    holder: Optional[str] = None
    permitted_uses: Optional[str] = None
    license: Optional[str] = None
    notes: Optional[str] = None


class Media(BaseModel):
    id: str
    type: MediaType = MediaType.OTHER
    title: Optional[str] = None
    url: Optional[str] = None
    # Local path once downloaded/embedded (stage 4 populates transcript/text).
    stored_path: Optional[str] = None
    mime_type: Optional[str] = None
    notes: Optional[str] = None


class Artwork(BaseModel):
    id: str
    title: str
    short_description: Optional[str] = None
    creation_date: Optional[DateRange] = None
    place_of_production: Optional[str] = None
    country: Optional[str] = None

    version: Optional[str] = None
    edition: Optional[str] = None

    people: list[Person] = Field(default_factory=list)
    institutions: list[Institution] = Field(default_factory=list)
    statements: list[Statement] = Field(default_factory=list)
    versions: list[Version] = Field(default_factory=list)
    migration_history: list[MigrationEvent] = Field(default_factory=list)
    rights: Optional[Rights] = None
    media: list[Media] = Field(default_factory=list)

    # Any source columns we did not map, preserved so nothing is lost.
    extra: dict[str, str] = Field(default_factory=dict)

    def missing_fields(self) -> list[str]:
        """Documentation-completeness check: which recommended fields are empty."""
        missing: list[str] = []
        if not self.short_description:
            missing.append("short_description")
        if not self.creation_date or not (
            self.creation_date.raw or self.creation_date.start
        ):
            missing.append("creation_date")
        if not (self.place_of_production or self.country):
            missing.append("place_of_production/country")
        if not self.people:
            missing.append("people (artist/collaborators)")
        if not self.institutions:
            missing.append("current owner/holding institution")
        if not self.rights or not self.rights.holder:
            missing.append("rights holder")
        if not any(s.type == StatementType.ARTIST for s in self.statements):
            missing.append("artist statement")
        return missing


class Dataset(BaseModel):
    """The full ingested dataset for one Excel upload."""

    source_file: Optional[str] = None
    artworks: list[Artwork] = Field(default_factory=list)

    def ingestion_report(self) -> dict:
        return {
            "source_file": self.source_file,
            "artwork_count": len(self.artworks),
            "completeness": [
                {"id": a.id, "title": a.title, "missing": a.missing_fields()}
                for a in self.artworks
            ],
        }
