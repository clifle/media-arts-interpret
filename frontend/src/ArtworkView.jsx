import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "./api.js";
import { Thumb, imgUrl } from "./Thumb.jsx";
import { generateReading, generateContextEssay, getKey, setKey } from "./criticalReading.js";
import { saveOutput } from "./submit.js";
import FeedbackBox from "./FeedbackBox.jsx";

const GEN_MODEL = "gpt-4.1-mini"; // model used by the browser-side generators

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

  // Live LLM generation state
  const [liveCells, setLiveCells] = useState(null);   // array as cells stream in
  const [genStatus, setGenStatus] = useState("");      // "", "running", "done", "error:..."
  const [askKey, setAskKey] = useState(false);
  const [keyInput, setKeyInput] = useState("");

  // Context & influences essay (live LLM, browser-side)
  const [liveEssay, setLiveEssay] = useState("");
  const [essayStatus, setEssayStatus] = useState("");  // "", "running", "done", "error:..."
  const [askKeyEssay, setAskKeyEssay] = useState(false);

  useEffect(() => {
    setArt(null); setCr(null); setActiveP("Holistic");
    setLiveCells(null); setGenStatus(""); setAskKey(false);
    setLiveEssay(""); setEssayStatus(""); setAskKeyEssay(false);
    api.artwork(id).then(setArt).catch(() => {});
    api.criticalReading(id).then(setCr).catch(() => {});
  }, [id]);

  async function runGeneration() {
    if (!getKey()) { setAskKey(true); return; }
    setGenStatus("running");
    setLiveCells([]);
    try {
      const cells = await generateReading(
        { title: art.title, date: art.creation_date?.raw, country: art.country,
          technique: art.extra?.technique_tags,
          artists: (art.people || []).filter((p) => p.role === "artist").map((p) => p.name),
          description_en: art.short_description },
        { onCell: (cell) => setLiveCells((prev) => [...(prev || []), cell]) }
      );
      setGenStatus("done");
      // Persist the generated reading to the repo (critical-reading-output/)
      // with date/time + LLM version. Non-fatal if the Worker isn't configured.
      const body = cells
        .map((c) => `## ${c.title}\n\n${c.text}`)
        .join("\n\n");
      saveOutput({ title: art.title, kind: "critical-reading", model: GEN_MODEL, text: body })
        .catch(() => {});
    } catch (e) {
      setGenStatus("error:" + (e.message || "failed"));
      if (e.message === "no-key") setAskKey(true);
    }
  }

  function saveKeyAndRun() {
    setKey(keyInput);
    setAskKey(false);
    setKeyInput("");
    runGeneration();
  }

  async function runEssay() {
    if (!getKey()) { setAskKeyEssay(true); return; }
    setEssayStatus("running");
    setLiveEssay("");
    try {
      const text = await generateContextEssay({
        title: art.title,
        date: art.creation_date?.raw,
        country: art.country,
        technique: art.extra?.technique_tags,
        artists: (art.people || []).filter((p) => p.role === "artist").map((p) => p.name),
        description_en: art.description_en || art.short_description,
        artist_bio: art.artist_bio,
      });
      setLiveEssay(text);
      setEssayStatus("done");
      saveOutput({ title: art.title, kind: "context-essay", model: GEN_MODEL, text })
        .catch(() => {});
    } catch (e) {
      setEssayStatus("error:" + (e.message || "failed"));
      if (e.message === "no-key") setAskKeyEssay(true);
    }
  }

  function saveKeyAndRunEssay() {
    setKey(keyInput);
    setAskKeyEssay(false);
    setKeyInput("");
    runEssay();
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
        <div className="cover" style={{ background: Thumb.css(art.id) }}>
          {art.cover && art.cover.url && (
            <img
              className="cover-img"
              src={imgUrl(art.cover.url)}
              alt={art.title}
              referrerPolicy="no-referrer"
              onError={(e) => { e.currentTarget.style.display = "none"; }}
            />
          )}
        </div>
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
              <Link key={t} className="tag tag-link" to={`/connections/tag:${encodeURIComponent(t.toLowerCase())}`}>
                {t}
              </Link>
            ))}
            {art.country && (
              <Link className="tag es tag-link" to={`/connections/country:${encodeURIComponent(art.country.toLowerCase())}`}>
                {art.country}
              </Link>
            )}
          </div>
        </div>
      </div>

      {art.images?.length > 0 && (
        <div className="panel">
          <h3>Images <span className="muted" style={{ fontSize: 13, fontFamily: "var(--sans)" }}>· retrieved from the web (see source)</span></h3>
          <div className="media-grid">
            {art.images.map((im, i) => (
              <figure key={i} className="media-item">
                <a href={im.source} target="_blank" rel="noreferrer">
                  <img src={imgUrl(im.url)} alt={art.title} loading="lazy" referrerPolicy="no-referrer"
                       onError={(e) => { e.currentTarget.closest("figure").style.display = "none"; }} />
                </a>
                <figcaption>
                  {im.source && <a href={im.source} target="_blank" rel="noreferrer">source ↗</a>}
                </figcaption>
              </figure>
            ))}
          </div>
        </div>
      )}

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

      <div className="panel">
        <h3>Context &amp; influences
          <span className="muted" style={{ fontSize: 13, fontFamily: "var(--sans)" }}>
            {" "}· the work in its technological &amp; historical moment (AI-assisted)
          </span>
        </h3>

        {/* Live-generated essay takes precedence; otherwise show the baked draft. */}
        {(liveEssay || cr?.context_essay) &&
          (liveEssay || cr.context_essay).split(/\n{2,}/).filter((p) => p.trim()).map((para, i) => (
            <p key={i} className="body-text">{para.trim()}</p>
          ))}

        <div className="gen-bar" style={{ marginTop: 10 }}>
          <button className="lbtn" onClick={runEssay} disabled={essayStatus === "running"}>
            {essayStatus === "running"
              ? "Developing…"
              : (liveEssay ? "Regenerate (LLM)" : "Develop the context & influences (LLM)")}
          </button>
          <span className="muted" style={{ fontSize: 12.5 }}>
            Generated live in your browser with your OpenAI key (kept only for this session).
          </span>
        </div>

        {askKeyEssay && (
          <div style={{ marginTop: 8 }}>
            <input className="search-box" type="password"
                   placeholder="sk-… (OpenAI API key, kept only in this browser session)"
                   value={keyInput} onChange={(e) => setKeyInput(e.target.value)} />
            <button className="gen-btn" style={{ marginTop: 8 }} onClick={saveKeyAndRunEssay}>
              Save &amp; generate
            </button>
          </div>
        )}
        {essayStatus.startsWith("error") && (
          <div className="gate-err" style={{ marginTop: 6 }}>
            {essayStatus.slice(6) === "no-key" ? "Enter your OpenAI key above." : essayStatus.slice(6)}
          </div>
        )}
        <FeedbackBox context={`${art.title} — context & influences`} compact />
      </div>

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

      {/* Button: develop the LLM narrative live, following the framework */}
      <div className="gen-bar">
        <button className="gen-btn" onClick={runGeneration}
                disabled={genStatus === "running"}>
          {genStatus === "running" ? "Generating narrative…"
            : "✦ Develop the critical narrative (LLM)"}
        </button>
        <span className="muted" style={{ fontSize: 12.5 }}>
          Generates all nine cells live via the language model, following the
          philosophical framework.
        </span>
      </div>

      {askKey && (
        <div className="panel">
          <h4 style={{ marginTop: 0 }}>OpenAI key needed</h4>
          <p className="muted" style={{ marginTop: 0 }}>
            Live generation runs in your browser and needs an OpenAI API key. It is
            kept only in this browser session (never uploaded or stored). Paste a key:
          </p>
          <input className="search-box" type="password" placeholder="sk-..."
                 value={keyInput} onChange={(e) => setKeyInput(e.target.value)} />
          <button className="gen-btn" style={{ marginTop: 10 }} onClick={saveKeyAndRun}>
            Save &amp; generate
          </button>
        </div>
      )}

      {genStatus.startsWith("error:") && (
        <div className="panel"><p className="gate-err" style={{ margin: 0 }}>
          Generation failed: {genStatus.slice(6)}
        </p></div>
      )}

      {liveCells && liveCells.length > 0 && (
        <div className="panel">
          <h3 style={{ marginTop: 0 }}>
            Live narrative {genStatus === "running" ? `(${liveCells.length}/9…)` : "(freshly generated)"}
          </h3>
          {liveCells.map((c) => (
            <div key={c.cell_id} style={{ marginBottom: 16 }}>
              <h4 style={{ marginBottom: 4 }}>{c.title}
                <span className="muted" style={{ fontSize: 12.5, fontFamily: "var(--sans)", fontWeight: 400 }}>
                  {" "}· {c.references.join(", ")}</span>
              </h4>
              <div className="muted" style={{ fontSize: 13, marginBottom: 4 }}>
                <strong>Key question:</strong> {c.key_question}
              </div>
              <p className="reading">{c.text}</p>
            </div>
          ))}
        </div>
      )}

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
            <FeedbackBox context={`${art.title} — critical reading`} />
          </div>
        </>
      )}

      <div className="panel" style={{ background: "transparent", border: "none", padding: "8px 0" }}>
        <FeedbackBox context={`${art.title} — page`} />
      </div>
    </>
  );
}
