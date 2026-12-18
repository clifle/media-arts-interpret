import React, { useEffect, useMemo, useState } from "react";
import { NavLink, Route, Routes, useNavigate } from "react-router-dom";
import { api } from "./api.js";
import ArtworkView from "./ArtworkView.jsx";
import GraphView from "./GraphView.jsx";
import ConnectionsView from "./ConnectionsView.jsx";
import About from "./About.jsx";
import { Thumb, imgUrl } from "./Thumb.jsx";

function TopBar({ meta }) {
  return (
    <div className="topbar">
      <NavLink to="/" className="brand">media arts<span className="dot">.</span>interpret</NavLink>
      <nav className="topnav">
        <NavLink to="/" end>Catalogue</NavLink>
        <NavLink to="/graph">Visualisation</NavLink>
        <NavLink to="/about">Collections</NavLink>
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
  const [semantic, setSemantic] = useState(null); // {ids:[...], mode} or null
  const [searching, setSearching] = useState(false);

  const countries = useMemo(() => {
    const c = {};
    artworks.forEach((a) => { if (a.country) c[a.country] = (c[a.country] || 0) + 1; });
    return Object.entries(c).sort((a, b) => b[1] - a[1]).slice(0, 8);
  }, [artworks]);

  // Semantic search (debounced) over the baked vector index.
  useEffect(() => {
    const term = q.trim();
    if (term.length < 2) { setSemantic(null); return; }
    setSearching(true);
    const h = setTimeout(async () => {
      const r = await api.search(term);
      setSemantic({ order: r.results.map((x) => x.artwork_id),
                    rank: Object.fromEntries(r.results.map((x, i) => [x.artwork_id, i])),
                    mode: r.mode });
      setSearching(false);
    }, 220);
    return () => clearTimeout(h);
  }, [q]);

  const filtered = useMemo(() => {
    let list = artworks;
    if (country) list = list.filter((a) => a.country === country);
    if (semantic) {
      const inResults = new Set(semantic.order);
      list = list.filter((a) => inResults.has(a.id))
                 .sort((a, b) => semantic.rank[a.id] - semantic.rank[b.id]);
    }
    return list;
  }, [artworks, country, semantic]);

  return (
    <>
      <section className="hero">
        <div className="wrap">
          <div className="kicker">VIDA · Art &amp; Artificial Life · Spain</div>
          <h1>AI-Assisted Critical Interpretations of Media Arts</h1>
          <p>
            From the VIDA Art &amp; Artificial Life Awards and Spain-connected
            Collections: A Catalogue of {artworks.length} Media Artworks, their
            Documentation and Representation, and Multiple Perspectives for Critical
            Interpretation.
          </p>
          <div className="hero-search">
            <input
              placeholder="Semantic search — try “robots and genetic engineering”, “redes y datos”…"
              value={q}
              onChange={(e) => setQ(e.target.value)}
            />
          </div>
          {q.trim().length >= 2 && (
            <div className="pill" style={{ marginTop: 8 }}>
              {searching ? "searching…"
                : `${filtered.length} results · ${semantic?.mode === "semantic" ? "semantic (vector) search" : "text match"}`}
              {semantic && <> · <a onClick={() => setQ("")} style={{ cursor: "pointer" }}>clear</a></>}
            </div>
          )}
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
                {a.images && a.images.length > 0 && (
                  <img
                    className="thumb-img"
                    src={imgUrl(a.images[0].url)}
                    alt={a.title}
                    loading="lazy"
                    referrerPolicy="no-referrer"
                    onError={(e) => { e.currentTarget.style.display = "none"; }}
                  />
                )}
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

async function sha256(text) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

function PasswordGate({ hash, onPass }) {
  const [pw, setPw] = useState("");
  const [err, setErr] = useState(false);
  async function submit(e) {
    e.preventDefault();
    if ((await sha256(pw)) === hash) {
      sessionStorage.setItem("mai_ok", "1");
      onPass();
    } else {
      setErr(true);
    }
  }
  return (
    <div className="gate">
      <form className="gate-box" onSubmit={submit}>
        <div className="brand" style={{ fontSize: 22, marginBottom: 6 }}>media arts<span className="dot">.</span>interpret</div>
        <p className="muted" style={{ marginTop: 0 }}>This site is private. Enter the password to continue.</p>
        <input
          type="password"
          className="search-box"
          placeholder="Password"
          autoFocus
          value={pw}
          onChange={(e) => { setPw(e.target.value); setErr(false); }}
        />
        {err && <div className="gate-err">Incorrect password.</div>}
        <button className="lbtn" style={{ marginTop: 10 }} type="submit">Enter</button>
      </form>
    </div>
  );
}

export default function App() {
  const [artworks, setArtworks] = useState([]);
  const [meta, setMeta] = useState(null);
  const pwHash = import.meta.env.VITE_PW_HASH || "";
  const [unlocked, setUnlocked] = useState(!pwHash || sessionStorage.getItem("mai_ok") === "1");

  useEffect(() => {
    if (!unlocked) return;
    api.artworks().then(setArtworks).catch(() => {});
    api.health().then(setMeta).catch(() => {});
  }, [unlocked]);

  if (!unlocked) return <PasswordGate hash={pwHash} onPass={() => setUnlocked(true)} />;

  return (
    <>
      <TopBar meta={meta} />
      <Routes>
        <Route path="/" element={<Home artworks={artworks} />} />
        <Route path="/artwork/:id" element={<div className="wrap"><ArtworkView /></div>} />
        <Route path="/graph" element={<div className="wrap"><GraphView /></div>} />
        <Route path="/connections/:id" element={<div className="wrap"><ConnectionsView /></div>} />
        <Route path="/about" element={<div className="wrap"><About /></div>} />
      </Routes>
    </>
  );
}
