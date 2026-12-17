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

const PERSPECTIVES = ["Holistic", "Fetishistic", "Dialectic"];

export default function ArtworkView() {
  const { id } = useParams();
  const [art, setArt] = useState(null);
  const [cr, setCr] = useState(null);
  const [activeP, setActiveP] = useState("Holistic");

  useEffect(() => {
    setArt(null); setCr(null); setActiveP("Holistic");
    api.artwork(id).then(setArt).catch(() => {});
    api.criticalReading(id).then(setCr).catch(() => {});
  }, [id]);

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

      {art.media?.length > 0 && (
        <div className="panel">
          <h3>Media <span className="muted" style={{ fontSize: 13, fontFamily: "var(--sans)" }}>· sourced from the web</span></h3>
          <div className="media-grid">
            {art.media.map((m, i) => (
              <figure key={i} className="media-item">
                {m.type === "video" && m.embed ? (
                  <div className="media-embed">
                    <iframe src={m.embed} title={m.title} allow="fullscreen; picture-in-picture"
                            allowFullScreen loading="lazy" />
                  </div>
                ) : m.type === "image" ? (
                  <a href={m.source} target="_blank" rel="noreferrer">
                    <img src={m.url} alt={m.title} loading="lazy" />
                  </a>
                ) : (
                  <a className="media-link" href={m.url} target="_blank" rel="noreferrer">{m.title} ↗</a>
                )}
                <figcaption>
                  {m.title}
                  {m.source && (<> · <a href={m.source} target="_blank" rel="noreferrer">source ↗</a></>)}
                </figcaption>
              </figure>
            ))}
          </div>
        </div>
      )}

      {(art.description_en || art.short_description) && (
        <div className="panel">
          <h3>Artwork description</h3>
          <div className="bilingual">
            <div>
              <div className="lang-label">English{art.description_lang === "es" ? " · translated" : ""}</div>
              <p className="body-text">{art.description_en || art.short_description}</p>
            </div>
            {art.description_es && (
              <div>
                <div className="lang-label">Español · original</div>
                <p className="body-text">{art.description_es}</p>
              </div>
            )}
          </div>
        </div>
      )}

      {art.artist_bio && (
        <div className="panel">
          <h3>Artist <span className="muted" style={{ fontSize: 13, fontFamily: "var(--sans)" }}>· biography</span></h3>
          <p className="body-text">{art.artist_bio}</p>
          {art.artist_bio_sources?.length > 0 && (
            <div className="related" style={{ marginTop: 6 }}>
              {art.artist_bio_sources.map((s, i) => (
                <a key={i} href={s} target="_blank" rel="noreferrer">source ↗</a>
              ))}
            </div>
          )}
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
        <h2>Critical reading</h2>
      </div>
      <p className="lens-intro">
        A single critical reading, built from a 3×3 matrix of <strong>perspectives</strong>
        (Holistic, Fetishistic, Dialectic) × <strong>methods</strong> (Circular,
        Symptomatic, Deconstructive), under control skills: anti-reductionism,
        plurality &amp; confidence with counter-readings, historical grounding, and
        reflexivity.
      </p>

      {!cr && <div className="center-note">Composing the critical reading…</div>}

      {cr && cr.cells.length === 0 && (
        <div className="panel">
          <p className="body-text muted">{cr.open_questions}</p>
        </div>
      )}

      {cr && cr.cells.length > 0 && (
        <>
          <div className="panel">
            <h3 style={{ marginTop: 0 }}>Description &amp; context</h3>
            <p className="body-text" style={{ marginBottom: 10 }}>{cr.perceptual_description}</p>
            {cr.context_note && <p className="body-text muted">{cr.context_note}</p>}
          </div>

          <div className="lens-grid">
            {PERSPECTIVES.map((p) => (
              <div
                key={p}
                className={"lens-pill" + (activeP === p ? " active" : "")}
                onClick={() => setActiveP(p)}
              >
                {p}
              </div>
            ))}
          </div>

          {cr.cells.filter((c) => c.perspective === activeP).map((c) => (
            <div key={c.cell_id} className="panel">
              <h3 style={{ marginTop: 0 }}>
                {c.title}
                <span className="muted" style={{ fontSize: 13, fontFamily: "var(--sans)", fontWeight: 400 }}>
                  {" "}· {c.references.join(", ")}
                </span>
              </h3>
              <div className="muted" style={{ fontSize: 13.5, marginBottom: 8 }}>
                <strong>Key question:</strong> {c.key_question}
              </div>
              <p className="reading">{c.text}</p>
              <div className="tagrow" style={{ marginTop: 10 }}>
                {c.required_output.map((f) => <span key={f} className="tag">{f}</span>)}
              </div>
              <div className="muted" style={{ fontSize: 12.5, marginTop: 8 }}>
                ⚠ Guards against: {c.main_risk}
              </div>
            </div>
          ))}

          <div className="panel">
            <h3 style={{ marginTop: 0 }}>Control checks</h3>
            <dl className="fields">
              {cr.control_checks.map((cc) => (
                <React.Fragment key={cc.name}>
                  <dt>{cc.name}</dt>
                  <dd>{cc.requirement} {cc.source !== "—" && <span className="muted">({cc.source})</span>}</dd>
                </React.Fragment>
              ))}
            </dl>
          </div>

          <div className="panel">
            <h3 style={{ marginTop: 0 }}>Open questions</h3>
            <p className="body-text">{cr.open_questions}</p>
            {cr.related_works?.length > 0 && (
              <>
                <h4 style={{ marginBottom: 8 }}>Related works</h4>
                <div className="related">
                  {cr.related_works.map((r) => (
                    <Link key={r.id} to={`/artwork/${r.id}`}>{r.label}</Link>
                  ))}
                </div>
              </>
            )}
          </div>
        </>
      )}
    </>
  );
}
