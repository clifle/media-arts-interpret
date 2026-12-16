import React, { useEffect, useMemo, useState } from "react";
import { NavLink, Route, Routes, useNavigate } from "react-router-dom";
import { api } from "./api.js";
import ArtworkView from "./ArtworkView.jsx";
import GraphView from "./GraphView.jsx";
import ConnectionsView from "./ConnectionsView.jsx";
import { Thumb } from "./Thumb.jsx";

function TopBar({ meta }) {
  return (
    <div className="topbar">
      <NavLink to="/" className="brand">media arts<span className="dot">.</span>interpret</NavLink>
      <nav className="topnav">
        <NavLink to="/" end>Catalogue</NavLink>
        <NavLink to="/graph">Visualisation</NavLink>
      </nav>
      {meta && (
        <span className="stat">
          {meta.artworks} works · {meta.graph_nodes} graph nodes · {meta.lenses} lenses
        </span>
      )}
    </div>
  );
}

function Home({ artworks }) {
  const navigate = useNavigate();
  const [q, setQ] = useState("");
  const [country, setCountry] = useState(null);

  const countries = useMemo(() => {
    const c = {};
    artworks.forEach((a) => { if (a.country) c[a.country] = (c[a.country] || 0) + 1; });
    return Object.entries(c).sort((a, b) => b[1] - a[1]).slice(0, 8);
  }, [artworks]);

  const filtered = useMemo(() => {
    const t = q.trim().toLowerCase();
    return artworks.filter((a) => {
      if (country && a.country !== country) return false;
      if (!t) return true;
      return (
        a.title.toLowerCase().includes(t) ||
        (a.artist || "").toLowerCase().includes(t) ||
        (a.technique || "").toLowerCase().includes(t) ||
        (a.country || "").toLowerCase().includes(t)
      );
    });
  }, [artworks, q, country]);

  return (
    <>
      <section className="hero">
        <div className="wrap">
          <div className="kicker">VIDA · Art &amp; Artificial Life · Spain</div>
          <h1>Reading media art through ten interpretive lenses.</h1>
          <p>
            A catalogue of {artworks.length} media artworks — from the VIDA Art &amp;
            Artificial Life Awards and Spain-connected collections — with full
            documentation, a knowledge graph, and ten perspectives through which to
            read each work.
          </p>
          <div className="hero-search">
            <input
              placeholder="Search by title, artist, medium, country…"
              value={q}
              onChange={(e) => setQ(e.target.value)}
            />
          </div>
          <div className="chips">
            <span className={"chip" + (!country ? " on" : "")} onClick={() => setCountry(null)}>All</span>
            {countries.map(([c, n]) => (
              <span key={c} className={"chip" + (country === c ? " on" : "")} onClick={() => setCountry(country === c ? null : c)}>
                {c} · {n}
              </span>
            ))}
          </div>
        </div>
      </section>

      <div className="wrap">
        <div className="section-head">
          <h2>Catalogue</h2>
          <span className="count">{filtered.length} works</span>
        </div>
        <div className="grid">
          {filtered.map((a) => (
            <article key={a.id} className="card" onClick={() => navigate(`/artwork/${a.id}`)}>
              <div className="thumb" style={{ background: Thumb.css(a.id) }}>
                {a.technique && <span className="tech">{a.technique.split(";")[0]}</span>}
              </div>
              <div className="body">
                <div className="t">{a.title}</div>
                <div className="a">{a.artist || "—"}</div>
                <div className="meta">
                  {[a.version, a.date, a.country].filter(Boolean).join(" · ")}
                </div>
              </div>
            </article>
          ))}
        </div>
        {filtered.length === 0 && <div className="center-note">No works match that search.</div>}
      </div>
    </>
  );
}

export default function App() {
  const [artworks, setArtworks] = useState([]);
  const [meta, setMeta] = useState(null);

  useEffect(() => {
    api.artworks().then(setArtworks).catch(() => {});
    api.health().then(setMeta).catch(() => {});
  }, []);

  return (
    <>
      <TopBar meta={meta} />
      <Routes>
        <Route path="/" element={<Home artworks={artworks} />} />
        <Route path="/artwork/:id" element={<div className="wrap"><ArtworkView /></div>} />
        <Route path="/graph" element={<div className="wrap"><GraphView /></div>} />
        <Route path="/connections/:id" element={<div className="wrap"><ConnectionsView /></div>} />
      </Routes>
    </>
  );
}
