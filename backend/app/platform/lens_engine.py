"""Lens engine: render an artwork through each of the 10 interpretive lenses.

For a given artwork and lens, the engine assembles context from the knowledge
graph (focused node types) and the retrieval index (related works/chunks), fills
the lens prompt, and asks an LLM to produce the "skill page" reading.

The LLM is swappable: `openai` (chat model) or `fake` (deterministic template
summary, no API key) so lens pages render locally with zero external services.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

import yaml

from app.models import Artwork, StatementType
from app.platform.embeddings import RetrievalIndex
from app.platform.graph import KnowledgeGraph

LENSES_PATH = Path(__file__).parent / "lenses.yaml"


@dataclass
class Lens:
    id: str
    name: str
    description: str
    graph_focus: list[str]
    retrieval_query: str
    prompt: str


def load_lenses(path: Path = LENSES_PATH) -> list[Lens]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return [Lens(**l) for l in data["lenses"]]


# --- LLM providers -------------------------------------------------------

class FakeLLM:
    """Deterministic, no-network reading: structures the assembled context so the
    lens page is meaningful offline. Clearly marked as a non-generative draft."""

    def generate(self, system: str, prompt: str, context: dict[str, Any]) -> str:
        parts = [f"[{context.get('lens_name', 'Reading')}] of “{context.get('title', '')}”",
                 f"({context.get('date') or 'date n/d'}, {context.get('country') or 'place n/d'})",
                 ""]
        if context.get("description"):
            parts.append("Factual basis: " + context["description"][:360])
        if context.get("statements"):
            parts.append("On record: " + context["statements"][:240])
        if context.get("related_works"):
            parts.append("Related: " + context["related_works"])
        # Cell-aware offline draft: surface the operation + required fields so the
        # structured report is legible without an LLM.
        if context.get("key_question"):
            parts.append("")
            parts.append("Key question: " + context["key_question"])
        if context.get("required_output"):
            parts.append("Required fields (to be filled by the live reading): "
                         + ", ".join(context["required_output"]) + ".")
        parts.append("")
        parts.append(
            f"Operation: {context.get('lens_desc', '').rstrip('.')}. "
            "This is an offline draft — set AI_PROVIDER=openai with an API key for "
            "the full generated reading under the control skills (confidence, "
            "counter-reading, historical grounding, reflexivity)."
        )
        return "\n".join(parts)


class OpenAILLM:
    def __init__(self) -> None:
        from openai import OpenAI  # type: ignore

        self.client = OpenAI()
        self.model = os.getenv("LENS_MODEL", "gpt-4o-mini")

    def generate(self, system: str, prompt: str, context: dict[str, Any]) -> str:
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": prompt}],
            temperature=0.4,
        )
        return resp.choices[0].message.content or ""


def get_llm():
    if os.getenv("AI_PROVIDER", "fake").lower() == "openai" and os.getenv("OPENAI_API_KEY"):
        return OpenAILLM()
    return FakeLLM()


SYSTEM = (
    "You are a media-art curator and conservator writing a focused reading of one "
    "artwork through a single interpretive lens. Be concrete and grounded in the "
    "provided record. Do not invent facts; where the record is silent, say so. "
    "Keep to ~150-250 words, plain language."
)


# --- engine --------------------------------------------------------------

@dataclass
class LensPage:
    lens_id: str
    lens_name: str
    artwork_id: str
    artwork_title: str
    reading: str
    related_works: list[dict[str, str]] = field(default_factory=list)
    graph_focus_nodes: list[dict[str, str]] = field(default_factory=list)


class LensEngine:
    def __init__(self, kg: KnowledgeGraph, index: Optional[RetrievalIndex] = None,
                 lenses: Optional[list[Lens]] = None) -> None:
        self.kg = kg
        self.index = index
        self.lenses = lenses or load_lenses()
        self.llm = get_llm()
        self._by_id = {a_id: data for a_id, data in kg.g.nodes(data=True)}

    def _artwork_context(self, art: Artwork) -> dict[str, Any]:
        statements = " || ".join(f"{s.type.value}: {s.text}" for s in art.statements)
        artists = ", ".join(f"{p.name} ({p.role.value})" for p in art.people)
        collections = ", ".join(i.name for i in art.institutions)
        return {
            "title": art.title,
            "date": art.creation_date.raw if art.creation_date else "",
            "country": art.country or art.place_of_production or "",
            "technique": art.extra.get("technique_tags", ""),
            "description": art.short_description or "",
            "statements": statements,
            "artists": artists,
            "collections": collections,
        }

    def _graph_focus(self, artwork_id: str, focus_types: list[str]) -> list[dict[str, str]]:
        out = []
        for nb in self.kg.neighbors_of(artwork_id):
            if nb.get("type") in focus_types:
                out.append({"label": nb["label"], "type": nb["type"], "rel": nb["rel"]})
        return out

    def _related(self, art: Artwork, lens: Lens, ctx: dict[str, Any]) -> list[dict[str, str]]:
        related: list[dict[str, str]] = []
        if self.index:
            q = lens.retrieval_query.format(**{k: ctx.get(k, "") for k in
                                               ["title", "technique", "date", "country", "artists"]})
            seen = set()
            for hit in self.index.search(q, top_k=6):
                if hit.artwork_id == art.id or hit.artwork_id in seen:
                    continue
                seen.add(hit.artwork_id)
                label = self._by_id.get(hit.artwork_id, {}).get("label", hit.artwork_id)
                related.append({"id": hit.artwork_id, "label": label,
                                "why": f"{hit.kind}: {hit.text[:50]}"})
                if len(related) >= 4:
                    break
        # fall back to graph-shared connections
        if not related:
            for r in self.kg.shared_connections(art.id)[:4]:
                related.append({"id": r["id"], "label": r["label"],
                                "why": "shares " + ", ".join(r["via"][:2])})
        return related

    def render(self, art: Artwork, lens: Lens) -> LensPage:
        ctx = self._artwork_context(art)
        related = self._related(art, lens, ctx)
        focus_nodes = self._graph_focus(art.id, lens.graph_focus)
        ctx["related_works"] = "; ".join(r["label"] for r in related)
        ctx["graph_context"] = "; ".join(f"{n['label']} [{n['type']}]" for n in focus_nodes)
        ctx["lens_name"] = lens.name
        ctx["lens_desc"] = lens.description

        prompt = lens.prompt.format(**{k: ctx.get(k, "") for k in [
            "title", "artists", "date", "country", "technique", "description",
            "statements", "collections", "related_works", "graph_context"]})
        reading = self.llm.generate(SYSTEM, prompt, ctx)
        return LensPage(
            lens_id=lens.id, lens_name=lens.name, artwork_id=art.id,
            artwork_title=art.title, reading=reading,
            related_works=related, graph_focus_nodes=focus_nodes,
        )

    def render_all(self, art: Artwork, fast: bool = False) -> list[LensPage]:
        if not fast:
            return [self.render(art, lens) for lens in self.lenses]
        # Fast path (for static export): compute related works ONCE via the graph,
        # skip per-lens retrieval. Readings still differ per lens via the prompt.
        shared = [
            {"id": r["id"], "label": r["label"], "why": "shares " + ", ".join(r["via"][:2])}
            for r in self.kg.shared_connections(art.id)[:4]
        ]
        pages = []
        ctx0 = self._artwork_context(art)
        for lens in self.lenses:
            ctx = dict(ctx0)
            focus_nodes = self._graph_focus(art.id, lens.graph_focus)
            ctx["related_works"] = "; ".join(r["label"] for r in shared)
            ctx["graph_context"] = "; ".join(f"{n['label']} [{n['type']}]" for n in focus_nodes)
            ctx["lens_name"] = lens.name
            ctx["lens_desc"] = lens.description
            prompt = lens.prompt.format(**{k: ctx.get(k, "") for k in [
                "title", "artists", "date", "country", "technique", "description",
                "statements", "collections", "related_works", "graph_context"]})
            reading = self.llm.generate(SYSTEM, prompt, ctx)
            pages.append(LensPage(
                lens_id=lens.id, lens_name=lens.name, artwork_id=art.id,
                artwork_title=art.title, reading=reading,
                related_works=shared, graph_focus_nodes=focus_nodes,
            ))
        return pages


if __name__ == "__main__":
    from app.platform.dataset import load_dataset
    from app.platform.graph import build_graph

    ds = load_dataset()
    kg = build_graph(ds)
    idx = RetrievalIndex().build(ds)
    engine = LensEngine(kg, idx)
    art = next(a for a in ds.artworks if "pigeon" in a.id)
    print(f"Artwork: {art.title}\nLenses: {len(engine.lenses)}\n")
    for page in engine.render_all(art)[:3]:
        print("=" * 60)
        print(page.reading)
        print("related:", [r["label"] for r in page.related_works])
        print()
