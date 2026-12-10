"""Ingestion tests against the generated sample Excel."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from app.ingestion import ingest_excel
from app.models import MediaType, RoleType, StatementType

SAMPLE = Path(__file__).parent / "data" / "sample.xlsx"


@pytest.fixture(scope="module", autouse=True)
def _make_sample() -> None:
    SAMPLE.parent.mkdir(parents=True, exist_ok=True)
    script = Path(__file__).parents[1] / "scripts" / "make_sample_excel.py"
    subprocess.run([sys.executable, str(script), str(SAMPLE)], check=True)


def test_artwork_count() -> None:
    ds = ingest_excel(SAMPLE)
    assert len(ds.artworks) == 3


def test_scalars_and_dates() -> None:
    ds = ingest_excel(SAMPLE)
    tiempo = next(a for a in ds.artworks if a.title == "Tiempo líquido")
    assert tiempo.country == "Spain"
    assert tiempo.place_of_production == "Madrid"
    assert tiempo.version == "2.0"
    assert tiempo.creation_date.start == "1998"
    assert tiempo.creation_date.end == "2001"


def test_people_roles_and_parenthetical_role() -> None:
    ds = ingest_excel(SAMPLE)
    tiempo = next(a for a in ds.artworks if a.title == "Tiempo líquido")
    roles = {p.name: p.role for p in tiempo.people}
    assert roles["Marina Núñez"] == RoleType.ARTIST
    # "José Díaz (programming)" -> parsed name, role falls back to column role (artist)
    assert "José Díaz" in roles
    assert roles["Ana Ruiz"] == RoleType.TECHNICIAN


def test_statements_and_rights() -> None:
    ds = ingest_excel(SAMPLE)
    tiempo = next(a for a in ds.artworks if a.title == "Tiempo líquido")
    types = {s.type for s in tiempo.statements}
    assert StatementType.ARTIST in types
    assert StatementType.CURATORIAL in types
    assert tiempo.rights is not None
    assert tiempo.rights.holder == "Marina Núñez"
    assert "research" in (tiempo.rights.permitted_uses or "")


def test_media_typing() -> None:
    ds = ingest_excel(SAMPLE)
    tiempo = next(a for a in ds.artworks if a.title == "Tiempo líquido")
    mtypes = {m.type for m in tiempo.media}
    assert MediaType.VIDEO in mtypes
    assert MediaType.DOCUMENT in mtypes


def test_migration_history_events() -> None:
    ds = ingest_excel(SAMPLE)
    tiempo = next(a for a in ds.artworks if a.title == "Tiempo líquido")
    assert len(tiempo.migration_history) >= 2
    first = tiempo.migration_history[0]
    assert first.from_version and first.to_version


def test_completeness_report_flags_missing_artist_statement() -> None:
    ds = ingest_excel(SAMPLE)
    rednet = next(a for a in ds.artworks if a.title == "Red/Net")
    assert "artist statement" in rednet.missing_fields()
