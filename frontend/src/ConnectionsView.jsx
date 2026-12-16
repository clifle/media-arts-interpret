import React, { useEffect, useMemo, useRef, useState } from "react";
import cytoscape from "cytoscape";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "./api.js";

// Human labels for relationship types (shown on the edges).
const REL = {
  CREATED_BY: "created by", HELD_BY: "held by", HAS_STATEMENT: "statement",
  HAS_VERSION: "version", RIGHTS_HELD_BY: "rights", TAGGED: "technique",
  PRODUCED_IN: "produced in", AWARDED_IN: "awarded in",
  RELATES_TO_TECH: "technology", OF_TECH_ERA: "tech era", HAS_CONTEXT: "context",
};

export default function ConnectionsView() {
  const { id } = useParams();
  const navigate = useNavigate();
  const ref = useRef(null);
  const [data, setData] = useState(null);
  const [missing, setMissing] = useState(false);

  useEffect(() => {
    setData(null); setMissing(false);
    api.connections(decodeURIComponent(id)).then((d) => {
      if (!d) setMissing(true); else setData(d);
    });
  }, [id]);

  const total = useMemo(
    () => data ? Object.values(data.groups).reduce((s, a) => s + a.length, 0) : 0,
    [data]
  );

  useEffect(() => {
    if (!data || !ref.current) return;
    const { node, groups } = data;

    // Build an ego-graph: the selected node in the centre, every connected node
    // around it, edges labelled by relationship. Connected nodes of the same
    // type are placed on the same concentric ring.
    const centre = { data: { id: node.id, label: node.label, color: node.color, kind: "centre" } };
    const nodes = [centre];
    const edges = [];
    const seen = new Set([node.id]);
    Object.entries(groups).forEach(([type, items]) => {
      items.forEach((c, i) => {
        if (!seen.has(c.id)) {
          nodes.push({ data: { id: c.id, label: c.label, color: c.color, kind: type } });
          seen.add(c.id);
        }
        edges.push({ data: {
          id: `e${type}${i}`,
          source: c.dir === "in" ? c.id : node.id,
          target: c.dir === "in" ? node.id : c.id,
          label: REL[c.rel] || c.rel,
        } });
      });
    });

    const cy = cytoscape({
      container: ref.current,
      elements: [...nodes, ...edges],
      style: [
        { selector: "node", style: {
          "background-color": "data(color)", label: "data(label)", color: "#e6e2da",
          "font-size": 11, "font-family": "Inter, sans-serif", "text-wrap": "wrap",
          "text-max-width": 120, "text-valign": "bottom", "text-margin-y": 4,
          "text-background-color": "#0e0e12", "text-background-opacity": 0.6,
          "text-background-padding": 3, width: 16, height: 16 } },
        { selector: 'node[kind="centre"]', style: {
          width: 34, height: 34, "font-size": 15, "font-weight": 700, color: "#fff",
          "border-width": 3, "border-color": "#fff" } },
        { selector: "edge", style: {
          width: 1.1, "line-color": "#4a505c", "target-arrow-color": "#4a505c",
          "target-arrow-shape": "triangle", "arrow-scale": 0.7, "curve-style": "bezier",
          label: "data(label)", "font-size": 8, color: "#9aa0aa",
          "text-background-color": "#0e0e12", "text-background-opacity": 0.7,
          "text-background-padding": 2, "text-rotation": "autorotate" } },
      ],
      layout: { name: "concentric", fit: true, padding: 60,
                concentric: (n) => (n.data("kind") === "centre" ? 100 : 1),
                levelWidth: () => 1, minNodeSpacing: 55, spacingFactor: 1.1 },
      wheelSensitivity: 0.2,
    });
    // click a surrounding node -> pivot to its own connections / artwork
    cy.on("tap", "node", (evt) => {
      const nid = evt.target.id();
      if (nid === node.id) return;
      navigate(`/connections/${encodeURIComponent(nid)}`);
    });
    cy.on("mouseover", "node", (e) => {
      cy.elements().addClass("dim"); e.target.removeClass("dim");
      e.target.connectedEdges().removeClass("dim").connectedNodes().removeClass("dim");
    });
    cy.on("mouseout", "node", () => cy.elements().removeClass("dim"));
    cy.style().selector(".dim").style({ opacity: 0.18 }).update();

    return () => cy.destroy();
  }, [data, navigate]);

  if (missing) return <div className="center-note">Node not found. <Link to="/graph">Back to the visualisation</Link></div>;
  if (!data) return <div className="center-note">Loading connections…</div>;

  const { node } = data;
  return (
    <>
      <Link to="/graph" className="back">← Visualisation</Link>
      <div className="section-head" style={{ marginTop: 10 }}>
        <h2><span className="conn-swatch" style={{ background: node.color }} />{node.label}</h2>
        <span className="count">{node.type} · {total} connections</span>
      </div>
      {node.type === "Artwork" && (
        <p style={{ marginTop: 0 }}>
          <Link to={`/artwork/${node.id}`} style={{ color: "var(--accent-2)" }}>
            Open the full artwork page →
          </Link>
        </p>
      )}
      <p className="muted" style={{ marginTop: 0 }}>
        The selected node (white ring) and everything it connects to. Click any
        surrounding node to pivot to its connections.
      </p>
      <div id="cy" ref={ref} />
      {total === 0 && <div className="center-note">This node has no recorded connections.</div>}
    </>
  );
}
