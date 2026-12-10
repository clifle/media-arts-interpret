import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "./api.js";
import { Thumb } from "./Thumb.jsx";

const ROLE_FIELDS = [
  ["artist", "Artists"],
  ["collaborator", "Collaborators"],
  ["technician", "Technicians"],
  ["designer", "Designers"],
  ["curator", "Curators"],
];

const people = (art, role) =>
  (art.people || []).filter((p) => p.role === role).map((p) => p.name).join("; ");
const statement = (art, type) =>
  (art.statements || []).filter((s) => s.type === type).map((s) => s.text).join("\n\n");

export default function ArtworkView() {
  const { id } = useParams();
  const [art, setArt] = useState(null);
  const [lenses, setLenses] = useState([]);
  const [activeLens, setActiveLens] = useState(null);
  const [page, setPage] = useState(null);

  useEffect(() => {
    setArt(null); setPage(null); setActiveLens(null);
    api.artwork(id).then(setArt).catch(() => {});
    api.lenses().then((ls) => {
      setLenses(ls);
      if (ls[0]) openLens(ls[0].id, id);
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  async function openLens(lensId, artId = id) {
    setActiveLens(lensId);
    const p = await api.lensPage(artId, lensId);
    setPage(p);
  }

  if (!art) return <div className="center-note">Loading…</div>;

  const cd = art.creation_date ? art.creation_date.raw : "";
  const owner = (art.institutions || []).map((i) => i.name).join("; ");
  const rights = art.rights || {};
  const isES = (art.country || "").toLowerCase().includes("spain");

  return (
    <>
      <Link to="/" className="back">← Catalogue</Link>

      <div className="detail-hero">
        <div className="cover" style={{ background: Thumb.css(art.id) }} />
        <div>
          <div className="muted" style={{ fontSize: 13, letterSpacing: ".06em", textTransform: "uppercase" }}>
            {art.version || "Media artwork"}
          </div>
          <h1>{art.title}</h1>
          <div className="byline">
            {people(art, "artist") || "—"}
            {cd ? ` · ${cd}` : ""}{art.country ? ` · ${art.country}` : ""}
          </div>
          <div className="tagrow">
            {(art.extra?.technique_tags || "").split(";").map((t) => t.trim()).filter(Boolean).map((t) => (
              <span key={t} className="tag">{t}</span>
            ))}
            {isES && <span className="tag es">Spain</span>}
          </div>
        </div>
      </div>

      {art.short_description && (
        <div className="panel">
          <h3>Description</h3>
          <p className="body-text">{art.short_description}</p>
        </div>
      )}

      <div className="panel">
        <h3>Documentation</h3>
        <dl className="fields">
          <dt>ID</dt><dd>{art.id}</dd>
          {art.extra?.alternative_titles && (<><dt>Alternative titles</dt><dd>{art.extra.alternative_titles}</dd></>)}
          {ROLE_FIELDS.map(([r, label]) => {
            const v = people(art, r);
            return v ? (<React.Fragment key={r}><dt>{label}</dt><dd>{v}</dd></React.Fragment>) : null;
          })}
          <dt>Creation date</dt><dd>{cd || <span className="empty">not documented</span>}</dd>
          <dt>Version / edition</dt><dd>{[art.version, art.edition].filter(Boolean).join(" · ") || <span className="empty">—</span>}</dd>
          <dt>Migration history</dt><dd>{<span className="empty">{art.extra?.migration_history_note || "—"}</span>}</dd>
          <dt>Country / place</dt><dd>{art.country || <span className="empty">—</span>}</dd>
          <dt>Owner / collection</dt><dd>{owner || <span className="empty">—</span>}</dd>
          <dt>Technique / medium</dt><dd>{art.extra?.technique_tags || <span className="empty">—</span>}</dd>
          <dt>Rights holder</dt><dd>{rights.holder || <span className="empty">—</span>}</dd>
          <dt>Permitted uses</dt><dd>{rights.permitted_uses || <span className="empty">—</span>}</dd>
          {art.extra?.source_url && (<><dt>Source</dt><dd><a style={{ color: "var(--accent-2)" }} href={art.extra.source_url} target="_blank" rel="noreferrer">{art.extra.source_name || "source"} ↗</a></dd></>)}
        </dl>
      </div>

      {statement(art, "artist") && (
        <div className="panel"><h3>Artist statement</h3><p className="body-text">{statement(art, "artist")}</p></div>
      )}
      {statement(art, "curatorial") && (
        <div className="panel"><h3>Curatorial / producer statement</h3><p className="body-text">{statement(art, "curatorial")}</p></div>
      )}

      {art.context?.length > 0 && (
        <div className="panel">
          <h3>Context <span className="muted" style={{ fontSize: 13, fontFamily: "var(--sans)" }}>· from the web</span></h3>
          {art.context.map((c, i) => (
            <div key={i} style={{ marginBottom: 14 }}>
              <div style={{ fontWeight: 600, marginBottom: 2 }}>
                <span className="tag" style={{ marginRight: 8 }}>{c.kind}</span>{c.subject}
              </div>
              <p className="body-text" style={{ marginBottom: 4 }}>{c.text}</p>
              <div className="related">
                {(c.sources || []).map((s, j) => (
                  <a key={j} href={s} target="_blank" rel="noreferrer">source ↗</a>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      <div className="section-head" style={{ margin: "34px 0 12px" }}>
        <h2>Interpretive lenses</h2>
      </div>
      <p className="lens-intro">
        Read this work through up to ten perspectives. Each lens draws on the
        knowledge graph and surfaces related works seen through the same frame.
      </p>
      <div className="lens-grid">
        {lenses.map((l) => (
          <div
            key={l.id}
            className={"lens-pill" + (activeLens === l.id ? " active" : "")}
            title={l.description}
            onClick={() => openLens(l.id)}
          >
            {l.name}
          </div>
        ))}
      </div>

      {page && (
        <div className="panel">
          <h3 style={{ marginTop: 0 }}>{page.lens_name}</h3>
          <p className="reading">{page.reading}</p>
          {page.related_works?.length > 0 && (
            <>
              <h4 style={{ marginBottom: 8 }}>Related works</h4>
              <div className="related">
                {page.related_works.map((r) => (
                  <Link key={r.id} to={`/artwork/${r.id}`}>{r.label}</Link>
                ))}
              </div>
            </>
          )}
        </div>
      )}
    </>
  );
}
