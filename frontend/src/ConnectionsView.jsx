import React, { useEffect, useMemo, useRef, useState } from "react";
import cytoscape from "cytoscape";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "./api.js";
import { generateNodeNarrative, getKey, setKey } from "./criticalReading.js";
import { saveOutput } from "./submit.js";
import FeedbackBox from "./FeedbackBox.jsx";

const GEN_MODEL = "gpt-4.1-mini";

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
  const [hovered, setHovered] = useState("");

  // node-narrative generation
  const [narrative, setNarrative] = useState("");
  const [genStatus, setGenStatus] = useState("");
  const [askKey, setAskKey] = useState(false);
  const [keyInput, setKeyInput] = useState("");

  useEffect(() => {
    setData(null); setMissing(false);
    setNarrative(""); setGenStatus(""); setAskKey(false);
    api.connections(decodeURIComponent(id)).then((d) => {
      if (!d) setMissing(true); else setData(d);
    });
  }, [id]);

  async function runNarrative() {
    if (!getKey()) { setAskKey(true); return; }
    setGenStatus("running");
    try {
      const text = await generateNodeNarrative(data.node, data.groups);
      setNarrative(text);
      setGenStatus("done");
      saveOutput({ title: `${data.node.label} (${data.node.type})`,
                   kind: "node-narrative", model: GEN_MODEL, text }).catch(() => {});
    } catch (e) {
      setGenStatus("error:" + (e.message || "failed"));
      if (e.message === "no-key") setAskKey(true);
    }
  }
  function saveKeyAndRun() {
    setKey(keyInput); setAskKey(false); setKeyInput(""); runNarrative();
  }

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
          nodes.push({ data: { id: c.id, label: c.label, color: c.color, kind: type,
                               meaning: c.meaning } });
          seen.add(c.id);
        }
        // Edge label: for people, show the ACTUAL role (artist/curator/VIDA jury…),
        // otherwise the relationship type in plain words.
        let elabel = REL[c.rel] || c.rel;
        if (c.rel === "CREATED_BY") elabel = c.role_label || c.role || "created by";
        edges.push({ data: {
          id: `e${type}${i}`,
          source: c.dir === "in" ? c.id : node.id,
          target: c.dir === "in" ? node.id : c.id,
          label: elabel, meaning: c.meaning,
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
      if (e.target.data("meaning")) setHovered(e.target.data("meaning"));
    });
    cy.on("mouseout", "node", () => { cy.elements().removeClass("dim"); setHovered(""); });
    cy.style().selector(".dim").style({ opacity: 0.18 }).update();

    return () => cy.destroy();
  }, [data, navigate]);

  if (missing) return <div className="center-note">Node not found. <Link to="/graph">Back to the visualisation</Link></div>;
  if (!data) return <div className="center-note">Loading connections…</div>;

  const { node, groups } = data;
  const order = ["Artwork", "Person", "Institution", "Edition", "Country", "Tag",
                 "TechDomain", "TechEra", "Statement", "Version", "Rights", "Context"];
  const sortedTypes = Object.keys(groups).sort((a, b) => order.indexOf(a) - order.indexOf(b));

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
            Open the full artwork page (with its critical reading) →
          </Link>
        </p>
      )}

      {/* Narrate this node through its relations */}
      <div className="gen-bar">
        <button className="gen-btn" onClick={runNarrative} disabled={genStatus === "running"}>
          {genStatus === "running"
            ? "Narrating…"
            : `✦ Narrate ${node.label} through its relations (LLM)`}
        </button>
        <span className="muted" style={{ fontSize: 12.5 }}>
          Generates a relational critical narrative of this {node.type.toLowerCase()} and
          everything it connects to.
        </span>
      </div>

      {askKey && (
        <div className="panel">
          <h4 style={{ marginTop: 0 }}>OpenAI key needed</h4>
          <p className="muted" style={{ marginTop: 0 }}>
            Live generation runs in your browser and needs an OpenAI API key, kept only
            in this browser session. Paste a key:
          </p>
          <input className="search-box" type="password" placeholder="sk-..."
                 value={keyInput} onChange={(e) => setKeyInput(e.target.value)} />
          <button className="gen-btn" style={{ marginTop: 10 }} onClick={saveKeyAndRun}>
            Save &amp; narrate
          </button>
        </div>
      )}
      {genStatus.startsWith("error:") && (
        <div className="panel"><p className="gate-err" style={{ margin: 0 }}>
          Generation failed: {genStatus.slice(6)}</p></div>
      )}
      {narrative && (
        <div className="panel">
          <h3 style={{ marginTop: 0 }}>Relational narrative · {node.label}</h3>
          <p className="reading">{narrative}</p>
          <FeedbackBox context={`${node.label} (${node.type}) — relational narrative`} compact />
        </div>
      )}

      {/* Two columns: the ego-graph + a lateral list of related nodes. */}
      <div className="conn-layout">
        <div className="conn-graph-wrap">
          <p className="muted" style={{ marginTop: 0 }}>
            The selected node (white ring) and everything it connects to. Hover a
            node for the meaning; click any node to pivot to its connections.
          </p>
          <div id="cy" ref={ref} />
          <div className="conn-readout">{hovered || "Hover a connected node to see what the connection means."}</div>
        </div>

        <aside className="conn-side">
          <div className="conn-side-title">Related nodes</div>
          {sortedTypes.map((type) => (
            <div key={type} className="conn-side-group">
              <div className="conn-side-type">
                <span className="conn-swatch sm" style={{ background: groups[type][0].color }} />
                {type} <span className="muted">· {groups[type].length}</span>
              </div>
              {groups[type].map((c, i) => (
                <div key={i} className="conn-side-item">
                  <button className="conn-side-link" title={c.meaning}
                          onClick={() => navigate(`/connections/${encodeURIComponent(c.id)}`)}>
                    {c.label}
                  </button>
                  <div className="conn-side-meaning">{c.meaning}</div>
                  {c.isArtwork && (
                    <Link className="conn-side-reading" to={`/artwork/${c.id}`}>
                      → critical reading
                    </Link>
                  )}
                </div>
              ))}
            </div>
          ))}
        </aside>
      </div>
      {total === 0 && <div className="center-note">This node has no recorded connections.</div>}
    </>
  );
}
