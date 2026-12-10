import React, { useEffect, useState } from "react";
import { NavLink, Route, Routes, useNavigate } from "react-router-dom";
import { api } from "./api.js";
import ArtworkView from "./ArtworkView.jsx";
import GraphView from "./GraphView.jsx";

function Sidebar({ artworks, selectedId }) {
  const navigate = useNavigate();
  const [q, setQ] = useState("");
  const [results, setResults] = useState(null);

  async function runSearch(e) {
    e.preventDefault();
    if (!q.trim()) { setResults(null); return; }
    const r = await api.search(q, 15);
    setResults(r.results);
  }

  const list = results
    ? results.filter((r) => r.new_artwork).map((r) => ({ id: r.artwork_id, title: r.title, m: r.text }))
    : artworks;

  return (
    <div className="sidebar">
      <UploadBox onDone={() => window.location.reload()} />
      <form onSubmit={runSearch}>
        <input
          className="search-box"
          placeholder="Semantic search…"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
      </form>
      {results && (
        <div className="pill" style={{ margin: "8px 4px" }}>
          {list.length} matches · <a onClick={() => { setResults(null); setQ(""); }}>clear</a>
        </div>
      )}
      <div style={{ marginTop: 8 }}>
        {list.map((a) => (
          <div
            key={a.id}
            className={"art-item" + (a.id === selectedId ? " active" : "")}
            onClick={() => navigate(`/artwork/${a.id}`)}
          >
            <div className="t">{a.title}</div>
            <div className="m">{a.artist || a.m || ""}{a.country ? ` · ${a.country}` : ""}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

function UploadBox({ onDone }) {
  const [msg, setMsg] = useState("");
  async function onFile(e) {
    const f = e.target.files?.[0];
    if (!f) return;
    setMsg("Ingesting…");
    try {
      const r = await api.upload(f);
      setMsg(`Ingested ${r.ingested} artworks`);
      onDone?.();
    } catch (err) {
      setMsg("Upload failed");
    }
  }
  return (
    <div className="upload">
      <label className="pill">Upload Excel dataset</label>
      <input type="file" accept=".xlsx,.xls" onChange={onFile} />
      {msg && <div className="pill" style={{ marginTop: 6 }}>{msg}</div>}
    </div>
  );
}

export default function App() {
  const [artworks, setArtworks] = useState([]);
  const [health, setHealth] = useState(null);

  useEffect(() => {
    api.artworks().then(setArtworks).catch(() => {});
    api.health().then(setHealth).catch(() => {});
  }, []);

  const selectedId = window.location.pathname.startsWith("/artwork/")
    ? window.location.pathname.split("/artwork/")[1]
    : null;

  return (
    <div className="app">
      <header>
        <h1>Media Arts · Interpretation Platform</h1>
        <nav>
          <NavLink to="/" end>Artworks</NavLink>
          <NavLink to="/graph">Knowledge Graph</NavLink>
        </nav>
        {health && (
          <span className="pill" style={{ marginLeft: "auto" }}>
            {health.artworks} works · {health.graph_nodes} nodes · {health.lenses} lenses
          </span>
        )}
      </header>
      <div className="layout">
        <Sidebar artworks={artworks} selectedId={selectedId} />
        <div className="main">
          <Routes>
            <Route path="/" element={<Welcome count={artworks.length} />} />
            <Route path="/artwork/:id" element={<ArtworkView />} />
            <Route path="/graph" element={<GraphView />} />
          </Routes>
        </div>
      </div>
    </div>
  );
}

function Welcome({ count }) {
  return (
    <div>
      <h2>Interpreting {count} media artworks</h2>
      <p className="muted">
        A catalogue of media art (VIDA Art &amp; Artificial Life Awards and
        Spain-connected works) with a knowledge graph, semantic search, and ten
        interpretive lenses. Select an artwork, or explore the graph.
      </p>
      <p className="muted">
        Each artwork is documented with: ID, title &amp; alternative titles;
        artists / collaborators / technicians / designers / curators; creation
        date; version, edition &amp; migration history; country/place; owner /
        collection / institution; factual description; artist statement;
        curatorial / producer statement; rights holder &amp; permitted uses.
      </p>
    </div>
  );
}
