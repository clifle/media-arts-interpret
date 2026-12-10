import React, { useEffect, useMemo, useRef, useState } from "react";
import cytoscape from "cytoscape";
import { useNavigate } from "react-router-dom";
import { api } from "./api.js";

// Node types, their colours, and a human explanation (shown in the legend).
const TYPES = [
  { key: "Artwork", color: "#ff5a3c", label: "Artworks", help: "The media artworks themselves." },
  { key: "Person", color: "#7dd3c0", label: "People", help: "Artists, collaborators, technicians, designers, curators." },
  { key: "Institution", color: "#f2c14e", label: "Institutions", help: "Awarding bodies, collections, holding institutions." },
  { key: "Statement", color: "#b5e48c", label: "Statements", help: "Artist and curatorial / producer statements." },
  { key: "Version", color: "#4cc9f0", label: "Versions", help: "Versions / editions of a work." },
  { key: "Rights", color: "#e07a5f", label: "Rights", help: "Rights holders and permitted uses." },
  { key: "Tag", color: "#8a7cff", label: "Techniques", help: "Technique / medium tags (video, robotics, bioart…)." },
  { key: "Country", color: "#9aa0aa", label: "Countries", help: "Country / place of production." },
  { key: "Edition", color: "#ff8fab", label: "Award editions", help: "VIDA competition editions (3.0–16.0)." },
  { key: "TechDomain", color: "#20c997", label: "Technology domains", help: "Links to the Patrimonio Tecnológico archive by technology (telephony, networks, radio, computing…)." },
  { key: "TechEra", color: "#c77dff", label: "Technology eras", help: "Links to telecom-heritage objects of the same decade." },
  { key: "Context", color: "#ffd166", label: "Context", help: "Web-sourced context on artists, works and the VIDA exhibition framing." },
];

export default function GraphView() {
  const ref = useRef(null);
  const cyRef = useRef(null);
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [meta, setMeta] = useState(null);
  const [active, setActive] = useState(() => new Set(TYPES.map((t) => t.key)));

  useEffect(() => {
    api.graph().then(setData).catch(() => {});
    api.health().then(setMeta).catch(() => {});
  }, []);

  const typeCounts = useMemo(() => {
    const c = {};
    if (data) data.nodes.forEach((n) => { c[n.type] = (c[n.type] || 0) + 1; });
    return c;
  }, [data]);

  useEffect(() => {
    if (!data || !ref.current) return;
    const keep = active;
    const nodes = data.nodes.filter((n) => keep.has(n.type));
    const ids = new Set(nodes.map((n) => n.id));
    const edges = data.edges.filter((e) => ids.has(e.from) && ids.has(e.to));

    const cy = cytoscape({
      container: ref.current,
      elements: [
        ...nodes.map((n) => ({ data: { id: n.id, label: n.label, type: n.type, color: n.color } })),
        ...edges.map((e, i) => ({ data: { id: `e${i}`, source: e.from, target: e.to, label: e.label } })),
      ],
      style: [
        { selector: "node", style: {
          "background-color": "data(color)", label: "data(label)",
          color: "#d8d4cc", "font-size": 8, "font-family": "Inter, sans-serif",
          "text-wrap": "ellipsis", "text-max-width": 90, "text-valign": "bottom",
          "text-margin-y": 3, width: 11, height: 11, "min-zoomed-font-size": 7,
          "border-width": 0 } },
        { selector: 'node[type="Artwork"]', style: {
          width: 22, height: 22, "font-size": 11, color: "#fff", "font-weight": 600 } },
        { selector: 'node[type="TechDomain"],node[type="Edition"],node[type="Country"]', style: {
          width: 16, height: 16, "font-size": 9 } },
        { selector: "edge", style: {
          width: 0.5, "line-color": "#333842", "curve-style": "haystack", opacity: 0.55 } },
        { selector: ".faded", style: { opacity: 0.08, "text-opacity": 0 } },
        { selector: ".hi", style: { "border-width": 3, "border-color": "#ff5a3c" } },
      ],
      layout: { name: "cose", animate: false, nodeRepulsion: 9000, idealEdgeLength: 55,
                gravity: 0.25, numIter: 1200 },
      wheelSensitivity: 0.25,
    });
    cyRef.current = cy;

    cy.on("tap", 'node[type="Artwork"]', (evt) => navigate(`/artwork/${evt.target.id()}`));
    cy.on("mouseover", "node", (evt) => {
      const n = evt.target;
      cy.elements().addClass("faded");
      n.removeClass("faded").addClass("hi");
      n.neighborhood().removeClass("faded");
    });
    cy.on("mouseout", "node", () => cy.elements().removeClass("faded hi"));

    return () => cy.destroy();
  }, [data, active, navigate]);

  function toggle(key) {
    setActive((prev) => {
      const next = new Set(prev);
      next.has(key) ? next.delete(key) : next.add(key);
      return next;
    });
  }
  const only = (key) => setActive(new Set([key, "Artwork"]));
  const all = () => setActive(new Set(TYPES.map((t) => t.key)));

  const shownNodes = data ? data.nodes.filter((n) => active.has(n.type)).length : 0;

  return (
    <div>
      <div className="section-head" style={{ marginTop: 26 }}>
        <h2>Visualisation</h2>
        <span className="count">
          {shownNodes} nodes shown{meta ? ` · ${meta.patrimonio_objects?.toLocaleString?.() || meta.patrimonio_objects} Patrimonio Tecnológico objects linked` : ""}
        </span>
      </div>
      <p className="muted" style={{ marginTop: 0, maxWidth: "75ch" }}>
        A map of the catalogue: artworks and the people, institutions, statements,
        versions, rights, techniques, countries and award editions around them —
        plus <strong>technological connections</strong> to Fundación Telefónica's
        Patrimonio Tecnológico archive (telephony, networks, radio, computing…) by
        shared technology and era. Hover a node to focus its links; click an
        artwork to open it.
      </p>

      <div className="legend">
        <div className="legend-controls">
          <span className="legend-title">Show / hide</span>
          <button className="lbtn" onClick={all}>All</button>
        </div>
        <div className="legend-items">
          {TYPES.map((t) => (
            <button
              key={t.key}
              className={"legend-item" + (active.has(t.key) ? "" : " off")}
              title={t.help + (typeCounts[t.key] ? ` (${typeCounts[t.key]})` : "")}
              onClick={() => toggle(t.key)}
              onDoubleClick={() => only(t.key)}
            >
              <span className="swatch" style={{ background: t.color }} />
              {t.label}
              {typeCounts[t.key] ? <span className="n">{typeCounts[t.key]}</span> : null}
            </button>
          ))}
        </div>
        <div className="legend-hint">
          Click a type to toggle it · double-click to isolate it with artworks.
        </div>
      </div>

      <div id="cy" ref={ref} />
    </div>
  );
}
