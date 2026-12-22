"""Knowledge graph construction over the artwork dataset.

NetworkX is the in-memory computation/visualisation graph; Neo4j is an optional
persistent mirror (enabled via env). Nodes carry a `type` and label; edges carry
a relationship type. The same model builds both so they never diverge.

Node types:   Artwork, Person, Institution, Statement, Version, Rights, Tag, Country
Edge types:   CREATED_BY (role on edge), HELD_BY, HAS_STATEMENT, HAS_VERSION,
              RIGHTS_HELD_BY, TAGGED, PRODUCED_IN, AWARDED_IN
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Optional

import networkx as nx

import re as _re

from app.models import Artwork, Dataset, RoleType
from app.platform.patrimonio import (
    DOMAIN_LABELS as _DOMAIN_LABELS,
    art_domains as _art_domains,
    art_era as _art_era,
    load_patrimonio as _load_patrimonio,
)


def _slug_ctx(text: str) -> str:
    return _re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")


@dataclass
class GraphStats:
    nodes: int
    edges: int
    by_type: dict[str, int]


class KnowledgeGraph:
    def __init__(self) -> None:
        self.g = nx.MultiDiGraph()
        pt = _load_patrimonio()
        self._pt_eras = pt.eras
        self._pt_domains = pt.domains
        self._pt_examples = pt.domain_examples
        self._pt_total = pt.total

    # -- building ----------------------------------------------------------

    def _add_node(self, node_id: str, ntype: str, label: str, **attrs: Any) -> str:
        if not self.g.has_node(node_id):
            self.g.add_node(node_id, type=ntype, label=label, **attrs)
        return node_id

    def add_artwork(self, art: Artwork) -> None:
        a = self._add_node(
            art.id, "Artwork", art.title,
            description=art.short_description or "",
            date=(art.creation_date.raw if art.creation_date else None),
            version=art.version, edition=art.edition,
            country=art.country, technique=art.extra.get("technique_tags", ""),
            source_url=art.extra.get("source_url", ""),
        )

        # Country / place of production
        if art.country:
            c = self._add_node(f"country:{art.country.lower()}", "Country", art.country)
            self.g.add_edge(a, c, key="PRODUCED_IN", rel="PRODUCED_IN")

        # People with role on the edge
        for p in art.people:
            pid = self._add_node(p.id, "Person", p.name, role_label=p.role_label or "")
            self.g.add_edge(
                a, pid, key=f"CREATED_BY:{p.role.value}",
                rel="CREATED_BY", role=p.role.value, role_label=p.role_label or "",
            )

        # Institutions / collections
        for inst in art.institutions:
            iid = self._add_node(inst.id, "Institution", inst.name, relation=inst.relation)
            self.g.add_edge(a, iid, key="HELD_BY", rel="HELD_BY", relation=inst.relation)

        # Statements — the curatorial statement is excluded from the
        # visualisation (per request); artist/producer statements are kept.
        for s in art.statements:
            if s.type.value == "curatorial":
                continue
            sid = self._add_node(
                s.id, "Statement", f"{s.type.value} statement",
                stype=s.type.value, text=s.text, author=s.author or "",
            )
            self.g.add_edge(a, sid, key=f"HAS_STATEMENT:{s.type.value}",
                            rel="HAS_STATEMENT", stype=s.type.value)

        # Versions / editions
        for v in art.versions:
            vid = self._add_node(v.id, "Version", v.label, edition=v.edition, date=v.date)
            self.g.add_edge(a, vid, key="HAS_VERSION", rel="HAS_VERSION")

        # Rights
        if art.rights and art.rights.holder:
            rid = self._add_node(
                art.rights.id, "Rights", f"Rights: {art.rights.holder}",
                holder=art.rights.holder, permitted_uses=art.rights.permitted_uses or "",
            )
            self.g.add_edge(a, rid, key="RIGHTS_HELD_BY", rel="RIGHTS_HELD_BY")

        # Technique/medium tags
        tags = art.extra.get("technique_tags", "")
        for tag in [t.strip() for t in tags.replace(",", ";").split(";") if t.strip()]:
            tid = self._add_node(f"tag:{tag.lower()}", "Tag", tag)
            self.g.add_edge(a, tid, key="TAGGED", rel="TAGGED")

        # Award edition as a node (links works that share an edition)
        if art.version and art.version.startswith("VIDA"):
            eid = self._add_node(f"edition:{art.version.lower()}", "Edition", art.version)
            self.g.add_edge(a, eid, key="AWARDED_IN", rel="AWARDED_IN")

        # Technological connections to the Patrimonio Tecnológico archive:
        # link the artwork to technology-domain and technology-era nodes it shares
        # with the telecom-heritage collection.
        date_raw = art.creation_date.raw if art.creation_date else ""
        era = _art_era(date_raw)
        if era and era in self._pt_eras:
            nid = self._add_node(
                f"techera:{era}", "TechEra", f"Tech era · {era}",
                heritage_objects=self._pt_eras[era],
            )
            self.g.add_edge(a, nid, key="OF_TECH_ERA", rel="OF_TECH_ERA")
        for dom in _art_domains(art.extra.get("technique_tags", ""), art.short_description or ""):
            if dom in self._pt_domains:
                nid = self._add_node(
                    f"techdomain:{dom}", "TechDomain", _DOMAIN_LABELS.get(dom, dom),
                    heritage_objects=self._pt_domains[dom],
                    examples="; ".join(self._pt_examples.get(dom, [])[:3]),
                )
                self.g.add_edge(a, nid, key="RELATES_TO_TECH", rel="RELATES_TO_TECH")

        # Web-sourced context nodes (artist bios, work notes, the VIDA framing).
        from app.platform.context_data import (
            EXHIBITION_CONTEXT, artist_context_for, artwork_context_for,
        )
        for p in art.people:
            if p.role == RoleType.ARTIST:
                ctx = artist_context_for(p.name)
                if ctx:
                    cid = self._add_node(
                        f"context:artist:{_slug_ctx(ctx['subject'])}", "Context",
                        f"Context · {ctx['subject']}", text=ctx["text"],
                        sources="; ".join(ctx["sources"]))
                    self.g.add_edge(a, cid, key="HAS_CONTEXT", rel="HAS_CONTEXT")
        awc = artwork_context_for(art.version or "", art.title)
        if awc:
            cid = self._add_node(f"context:work:{a}", "Context",
                                 f"Context · {art.title}", text=awc["text"],
                                 sources="; ".join(awc["sources"]))
            self.g.add_edge(a, cid, key="HAS_CONTEXT", rel="HAS_CONTEXT")
        if (art.version or "").startswith("VIDA"):
            cid = self._add_node("context:vida", "Context",
                                 "Context · VIDA Awards", text=EXHIBITION_CONTEXT["text"],
                                 sources="; ".join(EXHIBITION_CONTEXT["sources"]))
            self.g.add_edge(a, cid, key="HAS_CONTEXT", rel="HAS_CONTEXT")

    def build(self, dataset: Dataset) -> "KnowledgeGraph":
        for art in dataset.artworks:
            self.add_artwork(art)
        return self

    # -- analysis ----------------------------------------------------------

    def stats(self) -> GraphStats:
        by_type: dict[str, int] = {}
        for _, data in self.g.nodes(data=True):
            by_type[data.get("type", "?")] = by_type.get(data.get("type", "?"), 0) + 1
        return GraphStats(self.g.number_of_nodes(), self.g.number_of_edges(), by_type)

    def neighbors_of(self, node_id: str) -> list[dict[str, Any]]:
        out = []
        for _, tgt, data in self.g.out_edges(node_id, data=True):
            out.append({"id": tgt, "rel": data.get("rel"),
                        "label": self.g.nodes[tgt].get("label"),
                        "type": self.g.nodes[tgt].get("type")})
        for src, _, data in self.g.in_edges(node_id, data=True):
            out.append({"id": src, "rel": data.get("rel"),
                        "label": self.g.nodes[src].get("label"),
                        "type": self.g.nodes[src].get("type"), "incoming": True})
        return out

    def subgraph_for_artwork(self, artwork_id: str, radius: int = 1) -> nx.MultiDiGraph:
        if not self.g.has_node(artwork_id):
            return nx.MultiDiGraph()
        nodes = set(nx.ego_graph(self.g.to_undirected(as_view=True), artwork_id,
                                 radius=radius).nodes())
        return self.g.subgraph(nodes).copy()

    def shared_connections(self, artwork_id: str) -> list[dict[str, Any]]:
        """Artworks sharing a person/tag/country/edition with the given one."""
        if not self.g.has_node(artwork_id):
            return []
        related: dict[str, set[str]] = {}
        for _, mid, d in self.g.out_edges(artwork_id, data=True):
            for src, _, d2 in self.g.in_edges(mid, data=True):
                if self.g.nodes[src].get("type") == "Artwork" and src != artwork_id:
                    related.setdefault(src, set()).add(self.g.nodes[mid].get("label"))
        return sorted(
            ({"id": k, "label": self.g.nodes[k].get("label"), "via": sorted(v)}
             for k, v in related.items()),
            key=lambda r: len(r["via"]), reverse=True,
        )

    # -- visualisation export ---------------------------------------------

    def to_vis_json(self, subgraph: Optional[nx.MultiDiGraph] = None,
                    layout: bool = True) -> dict[str, Any]:
        g = subgraph if subgraph is not None else self.g
        color = {
            "Artwork": "#ff5a3c", "Person": "#7dd3c0", "Institution": "#f2c14e",
            "Statement": "#b5e48c", "Version": "#4cc9f0", "Rights": "#e07a5f",
            "Tag": "#8a7cff", "Country": "#9aa0aa", "Edition": "#ff8fab",
            "TechDomain": "#20c997", "TechEra": "#c77dff", "Context": "#ffd166",
        }

        # Precompute a deterministic layout server-side so the browser just
        # draws (no in-browser physics on 1000+ nodes). Scaled to a large canvas.
        pos: dict = {}
        if layout:
            und = nx.Graph(g)
            n = max(und.number_of_nodes(), 1)
            try:
                # k tuned so clusters stay compact and legible, not spread thin.
                pos = nx.spring_layout(und, seed=42, k=1.4 / (n ** 0.5), iterations=120)
            except Exception:  # noqa: BLE001
                pos = nx.random_layout(und, seed=42)
            SCALE = 1700
            pos = {k: (float(xy[0]) * SCALE, float(xy[1]) * SCALE) for k, xy in pos.items()}

        deg = dict(g.degree())
        nodes = []
        for n, d in g.nodes(data=True):
            node = {
                "id": n, "label": d.get("label", n), "type": d.get("type"),
                "color": color.get(d.get("type"), "#999"),
                "title": d.get("description") or d.get("text") or d.get("label", ""),
                "degree": deg.get(n, 0),
            }
            if n in pos:
                node["x"], node["y"] = pos[n]
            nodes.append(node)
        edges = [
            {"from": u, "to": v, "label": d.get("rel"), "role": d.get("role", ""),
             "role_label": d.get("role_label", ""), "relation": d.get("relation", ""),
             "stype": d.get("stype", "")}
            for u, v, d in g.edges(data=True)
        ]
        return {"nodes": nodes, "edges": edges}

    # -- optional Neo4j sync ----------------------------------------------

    def sync_neo4j(self) -> bool:
        if os.getenv("NEO4J_ENABLED", "false").lower() != "true":
            return False
        try:
            from neo4j import GraphDatabase  # type: ignore
        except ImportError:
            print("neo4j driver not installed; skipping sync (pip install '.[graph]').")
            return False
        uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        user = os.getenv("NEO4J_USER", "neo4j")
        pwd = os.getenv("NEO4J_PASSWORD", "")
        driver = GraphDatabase.driver(uri, auth=(user, pwd))
        with driver.session() as sess:
            sess.run("MATCH (n) DETACH DELETE n")
            for n, d in self.g.nodes(data=True):
                sess.run(
                    f"MERGE (x:{d.get('type', 'Node')} {{id:$id}}) SET x += $props",
                    id=n, props={k: v for k, v in d.items() if isinstance(v, (str, int, float, bool))},
                )
            for u, v, d in self.g.edges(data=True):
                sess.run(
                    "MATCH (a {id:$u}),(b {id:$v}) "
                    f"MERGE (a)-[r:{d.get('rel', 'REL')}]->(b)",
                    u=u, v=v,
                )
        driver.close()
        return True


def build_graph(dataset: Dataset) -> KnowledgeGraph:
    return KnowledgeGraph().build(dataset)


if __name__ == "__main__":
    from app.platform.dataset import load_dataset

    kg = build_graph(load_dataset())
    s = kg.stats()
    print(f"nodes={s.nodes} edges={s.edges}")
    print("by type:", s.by_type)
    # demo: shared connections for a known work
    sample = next((n for n, d in kg.g.nodes(data=True)
                   if d.get("type") == "Artwork" and "autopoiesis" in n), None)
    if sample:
        print(f"\nShared connections for {sample}:")
        for r in kg.shared_connections(sample)[:5]:
            print(f"  {r['label']}  via {r['via']}")
