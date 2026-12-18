import React, { useEffect, useMemo, useRef, useState } from "react";
import cytoscape from "cytoscape";
import { useNavigate } from "react-router-dom";
import { api } from "./api.js";

// Node types, colours, explanation, and whether shown by default.
const TYPES = [
  { key: "Artwork", color: "#ff5a3c", label: "Artworks", help: "The media artworks themselves.", def: true },
  { key: "Edition", color: "#ff8fab", label: "Award editions", help: "VIDA competition editions (3.0–16.0).", def: true },
  { key: "TechDomain", color: "#20c997", label: "Technology domains", help: "Links to the Patrimonio Tecnológico archive by technology (telephony, networks, radio, computing…).", def: true },
  { key: "Country", color: "#9aa0aa", label: "Countries", help: "Country / place of production.", def: true },
  { key: "Tag", color: "#8a7cff", label: "Techniques", help: "Technique / medium tags (video, robotics, bioart…).", def: false },
  { key: "Person", color: "#7dd3c0", label: "People", help: "Artists, collaborators, technicians, designers, curators.", def: false },
  { key: "TechEra", color: "#c77dff", label: "Technology eras", help: "Links to telecom-heritage objects of the same decade.", def: true },
  { key: "Institution", color: "#f2c14e", label: "Institutions", help: "Awarding bodies, collections, holding institutions.", def: false },
  { key: "Context", color: "#ffd166", label: "Context", help: "Web-sourced context on artists, works and the VIDA framing.", def: false },
  { key: "Statement", color: "#b5e48c", label: "Statements", help: "Artist and curatorial / producer statements.", def: false },
  { key: "Version", color: "#4cc9f0", label: "Versions", help: "Versions / editions of a work.", def: false },
  { key: "Rights", color: "#e07a5f", label: "Rights", help: "Rights holders and permitted uses.", def: false },
];

const DEFAULT_ON = new Set(TYPES.filter((t) => t.def).map((t) => t.key));

export default function GraphView() {
  const ref = useRef(null);
  const cyRef = useRef(null);
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [meta, setMeta] = useState(null);
  const [active, setActive] = useState(() => new Set(DEFAULT_ON));
  const [ready, setReady] = useState(false);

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
    setReady(false);

    const keep = active;
    const nodes = data.nodes.filter((n) => keep.has(n.type));
    const ids = new Set(nodes.map((n) => n.id));
    const edges = data.edges.filter((e) => ids.has(e.from) && ids.has(e.to));
    const heavy = nodes.length > 550;
    const hasPositions = nodes.length > 0 && nodes[0].x != null;

    const cy = cytoscape({
      container: ref.current,
      elements: [
        ...nodes.map((n) => ({
          data: { id: n.id, label: n.label, type: n.type, color: n.color,
                  sz: 10 + Math.min(26, (n.degree || 0) * 1.4) },
          // use the server-precomputed position -> instant, no physics
          position: n.x != null ? { x: n.x, y: n.y } : undefined,
        })),
        ...edges.map((e, i) => ({ data: { id: `e${i}`, source: e.from, target: e.to } })),
      ],
      style: [
        { selector: "node", style: {
          "background-color": "data(color)", shape: "ellipse",
          width: "data(sz)", height: "data(sz)",
          label: "data(label)", color: "#f2efe9", "font-size": 13,
          "font-family": "Inter, sans-serif", "font-weight": 500,
          "text-wrap": "ellipsis", "text-max-width": 140,
          "text-valign": "bottom", "text-margin-y": 4,
          "min-zoomed-font-size": 6, "text-background-color": "#0e0e12",
          "text-background-opacity": 0.6, "text-background-padding": 3,
          "border-width": 1.5, "border-color": "#0e0e12" } },
        { selector: 'node[type="Artwork"]', style: {
          color: "#fff", "font-weight": 700, "font-size": 15, "z-index": 10,
          "border-width": 2, "border-color": "#fff" } },
        { selector: "edge", style: {
          width: 0.8, "line-color": "#3a3f4a", "curve-style": "haystack",
          opacity: heavy ? 0.22 : 0.5 } },
        { selector: ".faded", style: { opacity: 0.05, "text-opacity": 0 } },
        { selector: ".hi", style: { "border-width": 4, "border-color": "#ff5a3c", "z-index": 20 } },
        { selector: ".neighbour", style: { "text-opacity": 1 } },
      ],
      // Use the server-precomputed positions directly (preset = instant, no
      // physics on the main thread -> no freeze). Only fall back to a capped
      // force layout when positions are missing.
      layout: hasPositions
        ? { name: "preset", fit: true, padding: 50 }
        : {
            name: "cose", animate: false, fit: true, padding: 50,
            nodeRepulsion: 4500, idealEdgeLength: 38, edgeElasticity: 120,
            gravity: 0.35, numIter: heavy ? 150 : 350, randomize: true,
          },
      wheelSensitivity: 0.2,
      pixelRatio: 1,
      textureOnViewport: true,
      hideEdgesOnViewport: heavy,
      motionBlur: false,
    });
    cyRef.current = cy;
    cy.ready(() => setReady(true));

    // Click any node -> its dedicated Connections page (clear, separate view).
    cy.on("tap", "node", (evt) => navigate(`/connections/${encodeURIComponent(evt.target.id())}`));
    cy.on("mouseover", "node", (evt) => {
      const n = evt.target;
      cy.elements().addClass("faded");
      n.removeClass("faded").addClass("hi");
      n.neighborhood().removeClass("faded").addClass("neighbour");
    });
    cy.on("mouseout", "node", () => cy.elements().removeClass("faded hi neighbour"));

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
  const reset = () => setActive(new Set(DEFAULT_ON));
  const allOn = () => setActive(new Set(TYPES.map((t) => t.key)));
  const fit = () => cyRef.current && cyRef.current.fit(undefined, 50);
  const activeCount = active.size;
  const allCount = TYPES.length;

  const shown = data ? data.nodes.filter((n) => active.has(n.type)).length : 0;

  return (
    <div>
      <div className="section-head" style={{ marginTop: 26 }}>
        <h2>Visualisation</h2>
        <span className="count">
          {shown.toLocaleString()} of {data ? data.nodes.length.toLocaleString() : "…"} nodes
          {meta ? ` · ${(meta.patrimonio_objects || 0).toLocaleString()} Patrimonio Tecnológico objects linked` : ""}
        </span>
      </div>
      <p className="muted" style={{ marginTop: 0, maxWidth: "76ch" }}>
        A map of the catalogue. Bigger nodes = more connections; connected nodes
        cluster together. Hover to focus a node's links; click a node to open its
        connections page. Use the layers below to show or hide each kind of node.
      </p>

      <div className="legend">
        <div className="legend-controls">
          <span className="legend-title">Layers ({activeCount}/{allCount} shown)</span>
          <button className="lbtn" onClick={reset} title="Show only the essential node types: artworks, award editions, countries and technology links (a readable overview).">
            Core view (essentials)
          </button>
          <button className="lbtn" onClick={allOn} title="Show every node type at once, including people, statements, versions, rights and context (denser).">
            Show all {allCount} layers
          </button>
          <button className="lbtn" onClick={fit} title="Re-centre and zoom the graph so everything currently shown fits the window.">
            Re-centre / fit to screen
          </button>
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
          Click a layer to toggle · double-click to isolate it with artworks ·
          bigger nodes = more connections · click any node to see all its connections.
        </div>
      </div>

      <div id="cy" ref={ref} style={{ opacity: ready ? 1 : 0.4, transition: "opacity .3s" }} />
    </div>
  );
}
