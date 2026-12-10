import React, { useEffect, useRef, useState } from "react";
import cytoscape from "cytoscape";
import { useNavigate } from "react-router-dom";
import { api } from "./api.js";

export default function GraphView() {
  const ref = useRef(null);
  const navigate = useNavigate();
  const [info, setInfo] = useState("Loading graph…");

  useEffect(() => {
    let cy;
    api.graph().then((data) => {
      setInfo(`${data.nodes.length} nodes · ${data.edges.length} edges`);
      const elements = [
        ...data.nodes.map((n) => ({
          data: { id: n.id, label: n.label, type: n.type, color: n.color },
        })),
        ...data.edges.map((e, i) => ({
          data: { id: `e${i}`, source: e.from, target: e.to, label: e.label },
        })),
      ];
      cy = cytoscape({
        container: ref.current,
        elements,
        style: [
          { selector: "node", style: {
            "background-color": "data(color)", label: "data(label)",
            color: "#cfd3da", "font-size": 7, "text-wrap": "ellipsis",
            "text-max-width": 70, width: 10, height: 10 } },
          { selector: 'node[type="Artwork"]', style: { width: 18, height: 18, "font-size": 9 } },
          { selector: "edge", style: {
            width: 0.6, "line-color": "#3a3f49", "curve-style": "haystack",
            "target-arrow-shape": "none" } },
          { selector: ".faded", style: { opacity: 0.12 } },
          { selector: ".hi", style: { "border-width": 2, "border-color": "#e4572e" } },
        ],
        layout: { name: "cose", animate: false, nodeRepulsion: 6000, idealEdgeLength: 40 },
      });
      cy.on("tap", 'node[type="Artwork"]', (evt) => {
        navigate(`/artwork/${evt.target.id()}`);
      });
      cy.on("mouseover", "node", (evt) => {
        const n = evt.target;
        cy.elements().addClass("faded");
        n.removeClass("faded"); n.addClass("hi");
        n.neighborhood().removeClass("faded");
      });
      cy.on("mouseout", "node", () => cy.elements().removeClass("faded hi"));
    }).catch(() => setInfo("Failed to load graph"));
    return () => cy && cy.destroy();
  }, [navigate]);

  return (
    <div>
      <div className="section-head" style={{ marginTop: 26 }}>
        <h2>Knowledge graph</h2>
        <span className="count">{info}</span>
      </div>
      <p className="muted" style={{ marginTop: 0 }}>
        Artworks, people, institutions, statements, versions, rights, techniques,
        countries and award editions. Hover a node to focus its neighbourhood;
        click an artwork (large coloured node) to open it.
      </p>
      <div id="cy" ref={ref} />
    </div>
  );
}
