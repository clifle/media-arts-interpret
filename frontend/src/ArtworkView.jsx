import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "./api.js";

const ROLE_FIELDS = [
  ["artist", "Artists"],
  ["collaborator", "Collaborators"],
  ["technician", "Technicians"],
  ["designer", "Designers"],
  ["curator", "Curators"],
  ["producer", "Producers"],
];

function people(art, role) {
  return (art.people || []).filter((p) => p.role === role).map((p) => p.name).join("; ");
}

function statement(art, type) {
  return (art.statements || []).filter((s) => s.type === type).map((s) => s.text).join("\n\n");
}

export default function ArtworkView() {
  const { id } = useParams();
  const [art, setArt] = useState(null);
  const [lenses, setLenses] = useState([]);
  const [activeLens, setActiveLens] = useState(null);
  const [page, setPage] = useState(null);
  const [loadingPage, setLoadingPage] = useState(false);

  useEffect(() => {
    setArt(null); setPage(null); setActiveLens(null);
    api.artwork(id).then(setArt).catch(() => {});
    api.lenses().then(setLenses).catch(() => {});
  }, [id]);

  async function openLens(lensId) {
    setActiveLens(lensId);
    setLoadingPage(true);
    try {
      const p = await api.lensPage(id, lensId);
      setPage(p);
    } finally {
      setLoadingPage(false);
    }
  }

  if (!art) return <p className="muted">Loading…</p>;

  const cd = art.creation_date
    ? art.creation_date.raw ||
      [art.creation_date.start, art.creation_date.end].filter(Boolean).join("–")
    : "";
  const owner = (art.institutions || [])
    .map((i) => `${i.name}${i.relation ? ` (${i.relation})` : ""}`)
    .join("; ");
  const rights = art.rights || {};

  return (
    <div>
      <h2 style={{ marginBottom: 4 }}>{art.title}</h2>
      <div className="muted" style={{ marginBottom: 14 }}>
        {people(art, "artist")} {cd ? `· ${cd}` : ""} {art.country ? `· ${art.country}` : ""}
      </div>

      <div className="card">
        <dl className="fields">
          <dt>ID</dt><dd>{art.id}</dd>
          {art.extra?.alternative_titles && (<><dt>Alternative titles</dt><dd>{art.extra.alternative_titles}</dd></>)}
          {ROLE_FIELDS.map(([role, label]) => {
            const v = people(art, role);
            return v ? (<React.Fragment key={role}><dt>{label}</dt><dd>{v}</dd></React.Fragment>) : null;
          })}
          <dt>Creation date / range</dt><dd>{cd || <span className="muted">—</span>}</dd>
          <dt>Version</dt><dd>{art.version || <span className="muted">—</span>}</dd>
          <dt>Edition / award</dt><dd>{art.edition || <span className="muted">—</span>}</dd>
          <dt>Migration history</dt>
          <dd>{(art.migration_history || []).length
            ? art.migration_history.map((m) => m.description).join("; ")
            : <span className="muted">{art.extra?.migration_history_note || "—"}</span>}</dd>
          <dt>Country / place of production</dt><dd>{art.country || art.place_of_production || <span className="muted">—</span>}</dd>
          <dt>Current owner / collection / institution</dt><dd>{owner || <span className="muted">—</span>}</dd>
          <dt>Technique / medium</dt><dd>{art.extra?.technique_tags || <span className="muted">—</span>}</dd>
          <dt>Rights holder</dt><dd>{rights.holder || <span className="muted">—</span>}</dd>
          <dt>Permitted uses</dt><dd>{rights.permitted_uses || <span className="muted">—</span>}</dd>
          {art.extra?.source_url && (<><dt>Source</dt><dd><a href={art.extra.source_url} target="_blank" rel="noreferrer">{art.extra.source_name || "source"}</a></dd></>)}
        </dl>
      </div>

      {art.short_description && (
        <div className="card">
          <h3>Short factual description</h3>
          <p className="reading">{art.short_description}</p>
        </div>
      )}

      {statement(art, "artist") && (
        <div className="card"><h3>Artist statement</h3><p className="reading">{statement(art, "artist")}</p></div>
      )}
      {statement(art, "curatorial") && (
        <div className="card"><h3>Curatorial / Producer statement</h3><p className="reading">{statement(art, "curatorial")}</p></div>
      )}

      <h3>Interpretive lenses</h3>
      <p className="muted" style={{ marginTop: 0 }}>
        Read this artwork through up to ten perspectives. Each lens draws on the
        knowledge graph and related works.
      </p>
      <div className="lens-tabs">
        {lenses.map((l) => (
          <div
            key={l.id}
            className={"lens-tab" + (activeLens === l.id ? " active" : "")}
            title={l.description}
            onClick={() => openLens(l.id)}
          >
            {l.name}
          </div>
        ))}
      </div>

      {activeLens && (
        <div className="card">
          {loadingPage ? (
            <p className="muted">Composing reading…</p>
          ) : page ? (
            <>
              <h3 style={{ marginTop: 0 }}>{page.lens_name}</h3>
              <p className="reading">{page.reading}</p>
              {page.related_works?.length > 0 && (
                <>
                  <h4>Related works (this lens)</h4>
                  <div>
                    {page.related_works.map((r) => (
                      <a key={r.id} className="badge" href={`#/artwork/${r.id}`}>{r.label}</a>
                    ))}
                  </div>
                </>
              )}
              {page.graph_focus_nodes?.length > 0 && (
                <>
                  <h4>Graph focus</h4>
                  <div>
                    {page.graph_focus_nodes.map((n, i) => (
                      <span key={i} className="badge">{n.label} · {n.type}</span>
                    ))}
                  </div>
                </>
              )}
            </>
          ) : null}
        </div>
      )}
    </div>
  );
}
