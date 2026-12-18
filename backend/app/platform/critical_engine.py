"""Critical Reading engine — produces one structured 'Critical reading' per artwork.

Implements the owner's framework (critical_reading.py) through the Pipeline:
Describe → Contextualize → Interpret (nine cells, or a chosen one) → Critique →
Output. Each of the nine Perspective×Method cells is rendered with its operation,
key question, required output fields and main risk, under the Control Skills
(anti-reductionism, plurality+confidence+counter-readings, historical grounding,
reflexivity). Uses the same swappable LLM providers as the lens engine.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from app.models import Artwork, StatementType
from app.platform.critical_reading import (
    CONTROL_SKILLS,
    MATRIX,
    METHODS,
    PERSPECTIVES,
    PIPELINE,
    SKILLS,
    Cell,
)
import hashlib
import json
import os
from pathlib import Path

from app.platform.embeddings import RetrievalIndex
from app.platform.graph import KnowledgeGraph
from app.platform.lens_engine import get_llm

# Persistent cache of generated cell readings, so OpenAI is called at most once
# per (model, artwork, cell, description) and reused on later builds. Committed
# so the baked readings travel with the repo.
_CACHE_PATH = Path(__file__).resolve().parents[2] / "data/deploy/reading_cache.json"

CONTEXT_SYSTEM = (
    "You are a media-art historian writing a comprehensive, in-depth contextual "
    "essay about ONE artwork and its maker(s). Relate the work's content to: "
    "(1) the technology it uses and that technology's own history — including the "
    "telecommunications and computing lineage (telephony, broadcast, data networks, "
    "computing, robotics, biotech) that Fundación Telefónica's Patrimonio Tecnológico "
    "archive documents; (2) the historical and cultural moment of its making; "
    "(3) likely artistic influences, precedents and lineages (named movements, "
    "artists or works where plausible); and (4) its place within the media-art "
    "production of its period, especially the artificial-life / VIDA milieu. "
    "Write grounded, specific prose — anchor claims to the work's date, place, "
    "medium and documented features. Clearly mark informed art-historical inference "
    "as such (e.g. 'this situates it alongside…'), and never fabricate specific "
    "facts (exhibitions, prizes, quotes) not supported by the record. "
    "Four short paragraphs, ~280–380 words, plain language, no headers."
)

SYSTEM = (
    "You are an art-theory interpretation engine producing a 'Critical reading' of a "
    "single artwork under a strict framework. For the requested Perspective×Method cell: "
    "perform its operation, answer its key question, and return EXACTLY the required "
    "output fields. Obey the control skills at all times: (1) anti-reductionism — do not "
    "flatten the work into a code; (2) give a confidence level and at least one "
    "counter-reading; (3) historical grounding — anchor every claim to a date, source or "
    "visible feature, and where the record is silent, say so; (4) reflexivity — state your "
    "position and limits. Watch the named risk. ~140–220 words, plain language, grounded "
    "in the provided record only."
)


@dataclass
class CellReading:
    cell_id: str
    title: str
    perspective: str
    method: str
    key_question: str
    required_output: list[str]
    main_risk: str
    references: list[str]
    text: str


@dataclass
class CriticalReading:
    artwork_id: str
    artwork_title: str
    perceptual_description: str
    context_note: str
    cells: list[CellReading]
    control_checks: list[dict]
    pipeline: list[dict]
    related_works: list[dict] = field(default_factory=list)
    open_questions: str = ""
    context_essay: str = ""


class CriticalEngine:
    def __init__(self, kg: KnowledgeGraph, index: Optional[RetrievalIndex] = None):
        self.kg = kg
        self.index = index
        self.llm = get_llm()
        self._by_id = {a_id: data for a_id, data in kg.g.nodes(data=True)}
        self._provider = os.getenv("AI_PROVIDER", "fake").lower()
        self._model = os.getenv("LENS_MODEL", "offline")
        self._cache = self._load_cache()
        self._cache_dirty = False

    @staticmethod
    def _load_cache() -> dict:
        try:
            return json.loads(_CACHE_PATH.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            return {}

    def save_cache(self) -> None:
        if self._cache_dirty:
            _CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
            _CACHE_PATH.write_text(json.dumps(self._cache, ensure_ascii=False),
                                   encoding="utf-8")
            self._cache_dirty = False

    def _cache_key(self, art: Artwork, cell_id: str) -> str:
        basis = f"{self._provider}|{self._model}|{art.id}|{cell_id}|{art.short_description or ''}"
        return hashlib.sha256(basis.encode("utf-8")).hexdigest()[:24]

    # -- pipeline steps ----------------------------------------------------

    def _describe(self, art: Artwork) -> str:
        bits = []
        if art.extra.get("technique_tags"):
            bits.append(f"Medium/technique: {art.extra['technique_tags']}.")
        if art.short_description:
            bits.append(art.short_description)
        return " ".join(bits)[:600] or "No perceptual description on record."

    def _context(self, art: Artwork) -> str:
        parts = []
        cd = art.creation_date.raw if art.creation_date else None
        if cd:
            parts.append(f"Date: {cd}.")
        if art.country:
            parts.append(f"Place: {art.country}.")
        if art.institutions:
            parts.append("Collections/bodies: " + "; ".join(i.name for i in art.institutions) + ".")
        cur = " ".join(s.text for s in art.statements if s.type == StatementType.CURATORIAL)
        if cur:
            parts.append("Curatorial/producer framing: " + cur)
        return " ".join(parts)[:700] or "Limited paratextual context on record."

    def _related(self, art: Artwork) -> list[dict]:
        shared = self.kg.shared_connections(art.id)[:5]
        return [{"id": r["id"], "label": r["label"], "via": r["via"]} for r in shared]

    def _cell_context(self, art: Artwork) -> dict:
        return {
            "title": art.title,
            "date": (art.creation_date.raw if art.creation_date else "") or "date not documented",
            "country": art.country or "place not documented",
            "technique": art.extra.get("technique_tags", "") or "not documented",
            "description": art.short_description or "",
            "artists": ", ".join(p.name for p in art.people if p.role.value == "artist"),
            "statements": " || ".join(f"{s.type.value}: {s.text}" for s in art.statements),
        }

    def _prompt_for_cell(self, cell: Cell, ctx: dict) -> str:
        return (
            f"ARTWORK: \"{ctx['title']}\" ({ctx['date']}, {ctx['country']}).\n"
            f"Medium/technique: {ctx['technique']}.\n"
            f"Artists: {ctx['artists']}.\n"
            f"Factual basis: {ctx['description']}\n"
            f"Statements on record: {ctx['statements'] or 'none'}\n\n"
            f"PERSPECTIVE — {cell.perspective}: {PERSPECTIVES[cell.perspective]}\n"
            f"METHOD — {cell.method}: {METHODS[cell.method]}\n\n"
            f"OPERATION: {cell.operation}\n"
            f"KEY QUESTION: {cell.key_question}\n"
            f"RETURN THESE FIELDS: {', '.join(cell.required_output)}.\n"
            f"GUARD AGAINST THIS RISK: {cell.main_risk}\n"
            f"Reference frame: {', '.join(cell.references)}."
        )

    def render_cell(self, art: Artwork, cell: Cell, ctx: Optional[dict] = None) -> CellReading:
        ctx = ctx or self._cell_context(art)
        prompt = self._prompt_for_cell(cell, ctx)
        # Reuse a cached generation when available (so OpenAI is called at most
        # once per work+cell across builds). Only cache real-provider output.
        key = self._cache_key(art, cell.id)
        ctx_payload = {
            **ctx, "lens_name": cell.title, "lens_desc": cell.operation,
            "key_question": cell.key_question, "required_output": cell.required_output,
            "related_works": "",
        }
        if self._provider == "openai" and key in self._cache:
            text = self._cache[key]
        else:
            try:
                text = self.llm.generate(SYSTEM, prompt, ctx_payload)
                # Only cache genuine OpenAI output — never a FakeLLM draft, even
                # when AI_PROVIDER=openai is set to READ the cache during an
                # offline rebuild (the LLM may be monkeypatched to FakeLLM).
                from app.platform.lens_engine import FakeLLM
                is_genuine = self._provider == "openai" and not isinstance(self.llm, FakeLLM)
                if is_genuine:
                    self._cache[key] = text
                    self._cache_dirty = True
                    # small pace to avoid burst rate-limits during bulk generation
                    import time as _t
                    _t.sleep(0.15)
            except Exception as e:  # noqa: BLE001 - e.g. network/API/rate-limit error
                # Degrade gracefully to the offline draft WITHOUT caching it, so a
                # retry later still generates the real reading.
                from app.platform.lens_engine import FakeLLM
                text = FakeLLM().generate(SYSTEM, prompt, ctx_payload)
                if not getattr(self, "_warned", False):
                    print(f"  ! OpenAI call failed ({type(e).__name__}); drafting this "
                          f"cell (not cached) — re-run to generate it for real.")
                    self._warned = True
        return CellReading(
            cell_id=cell.id, title=cell.title, perspective=cell.perspective,
            method=cell.method, key_question=cell.key_question,
            required_output=cell.required_output, main_risk=cell.main_risk,
            references=cell.references, text=text,
        )

    def _context_essay_prompt(self, art: Artwork) -> str:
        from app.platform.patrimonio import DOMAIN_LABELS, art_domains, art_era

        date_raw = (art.creation_date.raw if art.creation_date else "") or ""
        technique = art.extra.get("technique_tags", "")
        desc = art.extra.get("description_en", "") or art.short_description or ""
        domains = art_domains(technique, desc)
        domain_labels = [DOMAIN_LABELS.get(d, d) for d in domains]
        era = art_era(date_raw)

        artists = ", ".join(p.name for p in art.people if p.role.value == "artist")
        bio = art.extra.get("artist_bio", "")
        related = self._related(art)
        related_str = "; ".join(r["label"] for r in related) if related else "none documented"

        tech_line = (
            "Technological lineage it draws on (shared with Fundación Telefónica's "
            f"Patrimonio Tecnológico archive): {', '.join(domain_labels)}."
            if domain_labels else
            "Technological lineage: infer from the medium/technique below."
        )
        era_line = (
            f"Technological era / decade: {era} (the heritage archive holds "
            "contemporaneous telecom and computing objects of that decade)."
            if era else ""
        )
        return (
            f"ARTWORK: \"{art.title}\" ({date_raw or 'date not documented'}, "
            f"{art.country or 'place not documented'}).\n"
            f"Artist(s): {artists or 'not documented'}.\n"
            f"Medium/technique: {technique or 'not documented'}.\n"
            f"Description on record: {desc or 'none'}\n"
            f"Artist background on record: {bio or 'none'}\n"
            f"Works sharing context in this collection: {related_str}.\n"
            f"{tech_line}\n{era_line}\n\n"
            "Write the comprehensive contextual essay as instructed: connect the "
            "work's content to its technology and that technology's history, to the "
            "historical moment, to likely influences and precedents, and to the "
            "media-art production of its time."
        )

    def render_context_essay(self, art: Artwork) -> str:
        """A longer, in-depth essay relating the work's content to its
        technological and historical context, influences, and the media-art
        production of its moment. Generated once per work and cached."""
        key = self._cache_key(art, "context_essay_v1")
        if self._provider == "openai" and key in self._cache:
            return self._cache[key]
        prompt = self._context_essay_prompt(art)
        ctx_payload = {
            "title": art.title,
            "date": (art.creation_date.raw if art.creation_date else "") or "",
            "country": art.country or "",
            "description": art.extra.get("description_en", "") or art.short_description or "",
            "lens_name": "Context & influences",
            "lens_desc": "an in-depth contextual essay relating the work to its "
                         "technology, history, influences and media-art milieu",
        }
        try:
            text = self.llm.generate(CONTEXT_SYSTEM, prompt, ctx_payload)
            from app.platform.lens_engine import FakeLLM
            if self._provider == "openai" and not isinstance(self.llm, FakeLLM):
                self._cache[key] = text
                self._cache_dirty = True
                import time as _t
                _t.sleep(0.15)
            return text
        except Exception as e:  # noqa: BLE001
            from app.platform.lens_engine import FakeLLM
            if not getattr(self, "_warned", False):
                print(f"  ! OpenAI call failed ({type(e).__name__}); drafting context "
                      "essay (not cached) — re-run to generate it for real.")
                self._warned = True
            return FakeLLM().generate(CONTEXT_SYSTEM, prompt, ctx_payload)

    def render(self, art: Artwork, cells: Optional[list[str]] = None) -> CriticalReading:
        ctx = self._cell_context(art)
        # Only produce a reading when there is enough to interpret (task 5).
        eligible = art.extra.get("reading_eligible", "yes") != "no"
        if not eligible:
            reason = art.extra.get("reading_ineligible_reason", "insufficient data")
            return CriticalReading(
                artwork_id=art.id, artwork_title=art.title,
                perceptual_description=self._describe(art),
                context_note=self._context(art),
                cells=[], control_checks=[], pipeline=[],
                related_works=self._related(art),
                open_questions=(
                    "No critical reading is generated for this work: "
                    f"{reason}. A reading requires a substantive description plus "
                    "artist and date/place. The documentation above is shown as-is."
                ),
            )
        chosen = [c for c in MATRIX if (not cells or c.id in cells)]
        cell_readings = [self.render_cell(art, c, ctx) for c in chosen]
        # Only generate the full contextual essay on a complete render (not when
        # a single cell is requested, e.g. the browser-side per-cell button).
        essay = self.render_context_essay(art) if not cells else ""

        control_checks = [
            {"name": n, "requirement": r, "source": s} for n, r, s in CONTROL_SKILLS
        ]
        pipeline = [{"step": s, "detail": d} for s, d in PIPELINE]

        missing = art.missing_fields()
        open_q = (
            "Undocumented in the record (flagged by the historical-grounding control): "
            + "; ".join(missing)
            if missing else "The record is comparatively complete; open questions are interpretive."
        )

        return CriticalReading(
            artwork_id=art.id, artwork_title=art.title,
            perceptual_description=self._describe(art),
            context_note=self._context(art),
            cells=cell_readings,
            control_checks=control_checks,
            pipeline=pipeline,
            related_works=self._related(art),
            open_questions=open_q,
            context_essay=essay,
        )


if __name__ == "__main__":
    from app.platform.dataset import load_dataset
    from app.platform.graph import build_graph

    ds = load_dataset()
    kg = build_graph(ds)
    eng = CriticalEngine(kg)
    art = next(a for a in ds.artworks if "pigeon" in a.id)
    cr = eng.render(art)
    print(f"Critical reading of: {cr.artwork_title}")
    print("perceptual:", cr.perceptual_description[:120])
    print(f"cells: {len(cr.cells)}")
    for c in cr.cells[:2]:
        print("\n===", c.title, "===")
        print(c.text[:300])
    print("\ncontrol checks:", [c["name"] for c in cr.control_checks])
    print("open questions:", cr.open_questions[:120])
