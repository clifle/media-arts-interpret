import React, { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "./api.js";

// Human labels for relationship types.
const REL = {
  CREATED_BY: "created by", HELD_BY: "held by", HAS_STATEMENT: "has statement",
  HAS_VERSION: "has version", RIGHTS_HELD_BY: "rights held by", TAGGED: "technique",
  PRODUCED_IN: "produced in", AWARDED_IN: "awarded in",
  RELATES_TO_TECH: "relates to technology", OF_TECH_ERA: "of technology era",
  HAS_CONTEXT: "has context",
};

export default function ConnectionsView() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [missing, setMissing] = useState(false);

  useEffect(() => {
    setData(null); setMissing(false);
    api.connections(decodeURIComponent(id)).then((d) => {
      if (!d) setMissing(true); else setData(d);
    });
  }, [id]);

  if (missing) return <div className="center-note">Node not found. <Link to="/graph">Back to the visualisation</Link></div>;
  if (!data) return <div className="center-note">Loading connections…</div>;

  const { node, groups } = data;
  const total = Object.values(groups).reduce((s, arr) => s + arr.length, 0);
  const order = ["Artwork", "Person", "Institution", "Edition", "Country", "Tag",
                 "TechDomain", "TechEra", "Statement", "Version", "Rights", "Context"];
  const sortedTypes = Object.keys(groups).sort((a, b) => order.indexOf(a) - order.indexOf(b));

  return (
    <>
      <Link to="/graph" className="back">← Visualisation</Link>
      <div className="section-head" style={{ marginTop: 10 }}>
        <h2>
          <span className="conn-swatch" style={{ background: node.color }} />
          {node.label}
        </h2>
        <span className="count">{node.type} · {total} connections</span>
      </div>
      {node.title && node.title !== node.label && (
        <p className="muted" style={{ maxWidth: "80ch", marginTop: 0 }}>{node.title}</p>
      )}
      {node.type === "Artwork" && (
        <p style={{ marginTop: 0 }}>
          <Link to={`/artwork/${node.id}`} style={{ color: "var(--accent-2)" }}>
            Open the full artwork page →
          </Link>
        </p>
      )}

      {sortedTypes.map((type) => (
        <div key={type} className="panel">
          <h3 style={{ marginTop: 0 }}>
            {type} <span className="muted" style={{ fontSize: 14, fontFamily: "var(--sans)" }}>· {groups[type].length}</span>
          </h3>
          <div className="conn-list">
            {groups[type].map((c, i) => (
              <button
                key={i}
                className="conn-item"
                onClick={() => navigate(`/connections/${encodeURIComponent(c.id)}`)}
              >
                <span className="conn-swatch sm" style={{ background: c.color }} />
                <span className="conn-label">{c.label}</span>
                <span className="conn-rel">{REL[c.rel] || c.rel}{c.dir === "in" ? " ←" : ""}</span>
              </button>
            ))}
          </div>
        </div>
      ))}

      {total === 0 && <div className="center-note">This node has no recorded connections.</div>}
    </>
  );
}
