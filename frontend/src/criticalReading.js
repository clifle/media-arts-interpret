// Live "Critical reading" generator — runs the same 3×3 framework in the browser.
//
// It calls OpenAI directly from the browser using a key the visitor supplies
// (stored only in sessionStorage, never committed). This lets the button on the
// static GitHub Pages site generate narratives on demand. If a backend API is
// reachable, generateCell() uses it instead (so the key stays server-side).

const PERSPECTIVES = {
  Holistic:
    "The work read as a whole within its world (Heidegger: disclosure of a world, part/whole; Bourriaud: the work as a social interstice).",
  Fetishistic:
    "The work read as an object that holds value, desire or power (Marxian commodity fetishism as Adorno uses it). Give BOTH a demystifying output (what value hides) and a redeeming output (the truth the fetish form carries — loss, suffering).",
  Dialectic:
    "The work read through contradiction and mediation (Hegel; Adorno's negative dialectic — modern art as the social antithesis of society). Non-resolution is a valid result; do not force sublation.",
};

const METHODS = {
  Circular:
    "Hermeneutic loop between part and whole and between the work's horizon and the interpreter's (Heidegger's fore-structure, Jauss). State and revise your own prejudices.",
  Symptomatic:
    "Read what the work does NOT say — gaps, silences, the repressed. Default to Jameson (history as the absent cause; interpretation as unmasking) and ALWAYS add a surface-reading counter-check (Best & Marcus, Sontag): is the depth claim actually needed?",
  Deconstructive:
    "Find the binary oppositions and show how the work undermines its own hierarchy (Derrida). Examine the frame/parergon; treat the paratext as part of the work (Genette); trace the supplement and name the aporia.",
};

// The nine cells: operation, key question, required fields, risk, references.
export const MATRIX = [
  ["Holistic", "Circular", "Log the interpreter's fore-structure, then read each part against the whole work and its world.", "What world does the work set up, and what earth does it rest on?", ["world", "earth", "what is revealed", "what is concealed", "relations produced"], "The first reading is only confirmed; the aim is to enter the circle correctly.", ["Heidegger", "Bourriaud", "Panofsky"]],
  ["Holistic", "Symptomatic", "List what the work's world omits and name the historical cause of each omission.", "Which people, labour or conditions are absent from this world?", ["absence", "evidence", "cause", "surface-reading counter-check"], "Over-reading a hidden depth that the surface does not support.", ["Jameson", "Best & Marcus", "Genette"]],
  ["Holistic", "Deconstructive", "List what the frame includes and excludes, then test whether the unity depends on the frame.", "What does the frame exclude, and does the unity need that exclusion?", ["inside/outside map", "privileged term", "supplement"], "Treating a rhetorical gap as a fact about the work.", ["Derrida", "Genette", "Barthes"]],
  ["Fetishistic", "Circular", "Describe one revealing material detail, name the value attached to it, and check the detail against the whole work.", "What value rests on this detail, and does its material support that value?", ["detail", "material facts", "value projected", "fit with the whole"], "Confusing market price with meaning.", ["Adorno", "Panofsky", "Descartes/Beaney"]],
  ["Fetishistic", "Symptomatic", "Name the labour, desire or loss that the value conceals, and the truth the fetish form carries.", "What does the object's aura hide, and what does its form hold?", ["concealed relations", "trace of loss", "evidence"], "Only demystifying — Adorno also ties truth content to fetish character.", ["Adorno (fetishism & melancholy)", "Marx", "Jameson"]],
  ["Fetishistic", "Deconstructive", "Take one contradiction, absence or binary as the entry point, identify the privileged term, and test its dependence on the excluded term.", "Does the privileged term need what it excludes?", ["binary", "privileged term", "dependence (yes/no)", "supplement"], "Declaring everything a commodity, which ends the analysis.", ["Derrida", "Barthes", "Adorno"]],
  ["Dialectic", "Circular", "List each contradiction in order, link each to the next, and flag each as resolved or unresolved (resolution is optional).", "Which tension produces the next one, and does any settle?", ["ordered chain of contradictions", "status flag per link (resolved/unresolved)"], "Forcing a resolution — Adorno rejects the affirmative form.", ["Hegel", "Adorno", "Birnbaum"]],
  ["Dialectic", "Symptomatic", "Map a formal tension (composition, material, style) to a social tension and state the evidence.", "Which social tension appears in this form?", ["form feature", "social tension", "evidence", "confidence"], "Treating society as a fixed key to the work.", ["Adorno (social antithesis of society)", "Jameson"]],
  ["Dialectic", "Deconstructive", "Label the open tension resolvable (changed conditions could settle it), undecidable (nothing could), or undetermined (evidence does not decide).", "Could changed conditions settle the tension between A and B?", ["A", "B", "label (resolvable/undecidable/undetermined)", "condition named", "confidence"], "Merging the labels; the test is the author's own criterion.", ["Adorno", "Derrida"]],
];

const SYSTEM =
  "You are an art-theory interpretation engine producing a 'Critical reading' of a single artwork under a strict framework. For the requested Perspective×Method cell: perform its operation, answer its key question, and return EXACTLY the required output fields. Obey the control skills: (1) anti-reductionism — do not flatten the work into a code; (2) give a confidence level and at least one counter-reading; (3) historical grounding — anchor every claim to a date, source or visible feature, and where the record is silent, say so; (4) reflexivity — state your position and limits. Watch the named risk. ~140–220 words, plain language, grounded in the provided record only.";

function cellPrompt(cell, art) {
  const [perspective, method, operation, keyQ, required, risk, refs] = cell;
  const artists = (art.artists || []).join(", ");
  return (
    `ARTWORK: "${art.title}" (${art.date || "date not documented"}, ${art.country || "place not documented"}).\n` +
    `Medium/technique: ${art.technique || "not documented"}.\n` +
    `Artists: ${artists}.\n` +
    `Factual basis: ${art.description_en || art.description || ""}\n\n` +
    `PERSPECTIVE — ${perspective}: ${PERSPECTIVES[perspective]}\n` +
    `METHOD — ${method}: ${METHODS[method]}\n\n` +
    `OPERATION: ${operation}\n` +
    `KEY QUESTION: ${keyQ}\n` +
    `RETURN THESE FIELDS: ${required.join(", ")}.\n` +
    `GUARD AGAINST THIS RISK: ${risk}\n` +
    `Reference frame: ${refs.join(", ")}.`
  );
}

// Key handling (browser): stored in sessionStorage only.
export function getKey() {
  return sessionStorage.getItem("mai_openai_key") || "";
}
export function setKey(k) {
  if (k) sessionStorage.setItem("mai_openai_key", k.trim());
}

async function openaiChat(key, model, prompt) {
  const r = await fetch("https://api.openai.com/v1/chat/completions", {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${key}` },
    body: JSON.stringify({
      model: model || "gpt-4.1-mini",
      messages: [
        { role: "system", content: SYSTEM },
        { role: "user", content: prompt },
      ],
      temperature: 0.4,
    }),
  });
  if (!r.ok) {
    const t = await r.text();
    throw new Error(`OpenAI ${r.status}: ${t.slice(0, 160)}`);
  }
  const data = await r.json();
  return data.choices?.[0]?.message?.content?.trim() || "";
}

// Generate ALL nine cells for an artwork, calling onCell(cellReading) as each
// completes so the UI can stream them in.
export async function generateReading(art, { key, model, onCell } = {}) {
  const useKey = key || getKey();
  if (!useKey) throw new Error("no-key");
  const results = [];
  for (const cell of MATRIX) {
    const [perspective, method, , keyQ, required, risk, refs] = cell;
    const text = await openaiChat(useKey, model, cellPrompt(cell, art));
    const reading = {
      cell_id: `${perspective.toLowerCase()}_x_${method.toLowerCase()}`,
      title: `${perspective} × ${method}`,
      perspective, method, key_question: keyQ,
      required_output: required, main_risk: risk, references: refs, text,
    };
    results.push(reading);
    onCell && onCell(reading);
  }
  return results;
}

// ---- Node narrative: read ANY node (person / country / technology / edition /
// institution) through its relations in the knowledge graph, following the same
// critical stance. `node` = {label, type}; `groups` = {Type: [{label, meaning}...]}.

const NODE_SYSTEM =
  "You are a critical art-historical interpreter. Given one entity from a media-art " +
  "knowledge graph and the relations it holds to other entities, narrate what this " +
  "entity means THROUGH those relations. Read relationally (Bourriaud), stay " +
  "historically grounded (anchor claims to the named relations; where the record is " +
  "silent, say so), avoid reduction (Sontag), and note tensions or contradictions " +
  "(Adorno) rather than forcing resolution. Be concrete: cite the specific connected " +
  "works, people, countries or technologies by name. ~180–260 words, plain language.";

function nodeTypeFrame(type) {
  switch (type) {
    case "Person":
      return "This is a PERSON (artist, collaborator, technician, designer or curator). " +
             "Narrate their role across the works and the networks (institutions, " +
             "countries, technologies) they connect to.";
    case "Country":
      return "This is a COUNTRY / place of production. Narrate the media-art scene it " +
             "anchors through the works and artists tied to it, and its technological " +
             "character.";
    case "TechDomain":
      return "This is a TECHNOLOGY DOMAIN (e.g. telephony, data networks, computing), " +
             "shared with Fundación Telefónica's Patrimonio Tecnológico archive. Narrate " +
             "how the connected artworks engage this technology and what the link to the " +
             "telecom heritage reveals.";
    case "TechEra":
      return "This is a TECHNOLOGY ERA (a decade). Narrate what the connected works share " +
             "with the telecom-heritage objects of that period.";
    case "Tag":
      return "This is a TECHNIQUE / MEDIUM. Narrate what binds the works that use it.";
    case "Edition":
      return "This is a VIDA award EDITION. Narrate the concerns and tendencies of the " +
             "works recognised in it.";
    case "Institution":
      return "This is an INSTITUTION / collection / awarding body. Narrate its role in the " +
             "works it holds or awarded.";
    default:
      return "Narrate this entity through its relations.";
  }
}

function nodePrompt(node, groups) {
  const rels = [];
  for (const [type, items] of Object.entries(groups)) {
    const names = items.slice(0, 20).map((i) => i.label).join(", ");
    rels.push(`${type} (${items.length}): ${names}`);
  }
  return (
    `ENTITY: "${node.label}" — type: ${node.type}.\n` +
    `${nodeTypeFrame(node.type)}\n\n` +
    `ITS RELATIONS IN THE GRAPH:\n- ${rels.join("\n- ")}\n\n` +
    `Write one relational critical narrative of "${node.label}" through these relations, ` +
    `naming specific connected entities.`
  );
}

// ---- Context & influences essay: an in-depth contextual reading that relates
// the work's content to its technology, that technology's history (the telecom/
// computing lineage of Fundación Telefónica's Patrimonio Tecnológico), the
// historical moment, likely influences, and the media-art production of its time.

const CONTEXT_SYSTEM =
  "You are a media-art historian writing a comprehensive, in-depth contextual essay " +
  "about ONE artwork and its maker(s). Relate the work's content to: (1) the technology " +
  "it uses and that technology's own history — including the telecommunications and " +
  "computing lineage (telephony, broadcast, data networks, computing, robotics, biotech) " +
  "that Fundación Telefónica's Patrimonio Tecnológico archive documents; (2) the " +
  "historical and cultural moment of its making; (3) likely artistic influences, " +
  "precedents and lineages (named movements, artists or works where plausible); and " +
  "(4) its place within the media-art production of its period, especially the " +
  "artificial-life / VIDA milieu. Write grounded, specific prose — anchor claims to the " +
  "work's date, place, medium and documented features. Clearly mark informed art-" +
  "historical inference as such (e.g. 'this situates it alongside…'), and never fabricate " +
  "specific facts (exhibitions, prizes, quotes) not supported by the record. Four short " +
  "paragraphs, ~280–380 words, plain language, no headers.";

function contextPrompt(art) {
  const artists = (art.artists || []).join(", ");
  const bio = art.artist_bio || "";
  return (
    `ARTWORK: "${art.title}" (${art.date || "date not documented"}, ${art.country || "place not documented"}).\n` +
    `Artist(s): ${artists || "not documented"}.\n` +
    `Medium/technique: ${art.technique || "not documented"}.\n` +
    `Description on record: ${art.description_en || art.description || "none"}\n` +
    `Artist background on record: ${bio || "none"}\n\n` +
    "Write the comprehensive contextual essay as instructed: connect the work's content " +
    "to its technology and that technology's history, to the historical moment, to likely " +
    "influences and precedents, and to the media-art production of its time."
  );
}

export async function generateContextEssay(art, { key, model } = {}) {
  const useKey = key || getKey();
  if (!useKey) throw new Error("no-key");
  const r = await fetch("https://api.openai.com/v1/chat/completions", {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${useKey}` },
    body: JSON.stringify({
      model: model || "gpt-4.1-mini",
      messages: [
        { role: "system", content: CONTEXT_SYSTEM },
        { role: "user", content: contextPrompt(art) },
      ],
      temperature: 0.5,
    }),
  });
  if (!r.ok) throw new Error(`OpenAI ${r.status}: ${(await r.text()).slice(0, 160)}`);
  const data = await r.json();
  return data.choices?.[0]?.message?.content?.trim() || "";
}

export async function generateNodeNarrative(node, groups, { key, model } = {}) {
  const useKey = key || getKey();
  if (!useKey) throw new Error("no-key");
  const r = await fetch("https://api.openai.com/v1/chat/completions", {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${useKey}` },
    body: JSON.stringify({
      model: model || "gpt-4.1-mini",
      messages: [
        { role: "system", content: NODE_SYSTEM },
        { role: "user", content: nodePrompt(node, groups) },
      ],
      temperature: 0.45,
    }),
  });
  if (!r.ok) throw new Error(`OpenAI ${r.status}: ${(await r.text()).slice(0, 160)}`);
  const data = await r.json();
  return data.choices?.[0]?.message?.content?.trim() || "";
}
