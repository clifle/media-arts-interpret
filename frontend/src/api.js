// Static data client for GitHub Pages: loads the baked catalogue.json and
// answers all queries client-side (no backend). BASE_URL respects Vite's base
// so it works under /media-arts-interpret/ on GitHub Pages.

let _cache = null;

async function catalogue() {
  if (_cache) return _cache;
  // Cache-bust with the build hash so a new deploy never serves a stale JSON.
  const v = import.meta.env.VITE_BUILD || Date.now();
  const url = `${import.meta.env.BASE_URL}catalogue.json?v=${v}`;
  const r = await fetch(url, { cache: "no-cache" });
  if (!r.ok) throw new Error(`failed to load catalogue (${r.status})`);
  _cache = await r.json();
  return _cache;
}

function norm(s) {
  return (s || "")
    .toLowerCase()
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "");
}

// Produce a clear, human sentence explaining a connection between `node` and `o`.
// `dir` is "out" (node -> o) or "in" (o -> node). Returns a short phrase.
export function relationMeaning(node, o, edge, dir) {
  const A = node.label, B = o.label;
  const role = (edge.role || "").toLowerCase();
  const roleLabel = edge.role_label || "";
  const isArtworkA = node.type === "Artwork";

  switch (edge.label) {
    case "CREATED_BY": {
      // person's relation to the artwork, by role
      const roleName = roleLabel
        ? `${role || "contributor"} (${roleLabel})`
        : (role || "contributor");
      return isArtworkA
        ? `${B} is a ${roleName} of “${A}”.`
        : `${A} is a ${roleName} of “${B}”.`;
    }
    case "HELD_BY":
      return isArtworkA
        ? `“${A}” is held / awarded by ${B}${edge.relation ? ` (${edge.relation})` : ""}.`
        : `${A} holds / awarded “${B}”.`;
    case "HAS_STATEMENT":
      return isArtworkA
        ? `${B} is a ${edge.stype || ""} statement about “${A}”.`.replace("  ", " ")
        : `${A} is a statement about “${B}”.`;
    case "HAS_VERSION":
      return isArtworkA ? `${B} is a version/edition of “${A}”.`
                        : `${A} is a version/edition of “${B}”.`;
    case "RIGHTS_HELD_BY":
      return isArtworkA ? `Rights for “${A}” are recorded as: ${B}.`
                        : `${A} records the rights for “${B}”.`;
    case "TAGGED":
      return isArtworkA ? `“${A}” uses the technique/medium: ${B}.`
                        : `${B} is a work using the technique/medium: ${A}.`;
    case "PRODUCED_IN":
      return isArtworkA ? `“${A}” is produced in / linked to ${B}.`
                        : `${B} is a work produced in / linked to ${A}.`;
    case "AWARDED_IN":
      return isArtworkA ? `“${A}” was awarded in ${B}.`
                        : `${B} was awarded in ${A}.`;
    case "RELATES_TO_TECH":
      return isArtworkA
        ? `“${A}” relates to the technology domain ${B}, shared with Fundación Telefónica's Patrimonio Tecnológico archive.`
        : `${B} is a work relating to the technology domain ${A}.`;
    case "OF_TECH_ERA":
      return isArtworkA
        ? `“${A}” belongs to the technology era ${B} (shared with the telecom-heritage objects of that decade).`
        : `${B} is a work of the technology era ${A}.`;
    case "HAS_CONTEXT":
      return isArtworkA ? `${B} gives web-sourced context for “${A}”.`
                        : `${A} is context for “${B}”.`;
    default:
      return `${A} — ${edge.label} — ${B}`;
  }
}

export const api = {
  health: async () => {
    const c = await catalogue();
    return { status: "ok", ...c.meta };
  },

  artworks: async () => {
    const c = await catalogue();
    return c.artworks.map((a) => ({
      id: a.id,
      title: a.title,
      artist: (a.artists || []).join(", "),
      date: a.date,
      country: a.country,
      version: a.version,
      technique: a.technique,
      missing: a.missing,
    }));
  },

  artwork: async (id) => {
    const c = await catalogue();
    const a = c.artworks.find((x) => x.id === id);
    if (!a) throw new Error("not found");
    // shape into the record the ArtworkView expects
    return {
      id: a.id,
      title: a.title,
      extra: {
        alternative_titles: a.alternative_titles,
        technique_tags: a.technique,
        migration_history_note: a.migration_history,
        source_name: a.source_name,
        source_url: a.source_url,
      },
      people: [
        ...a.artists.map((n) => ({ name: n, role: "artist" })),
        ...a.collaborators.map((n) => ({ name: n, role: "collaborator" })),
        ...a.technicians.map((n) => ({ name: n, role: "technician" })),
        ...a.designers.map((n) => ({ name: n, role: "designer" })),
        ...a.curators.map((n) => ({ name: n, role: "curator" })),
      ],
      creation_date: a.date ? { raw: a.date } : null,
      version: a.version,
      edition: a.edition,
      migration_history: [],
      country: a.country,
      place_of_production: a.country,
      institutions: (a.owner || []).map((o) => ({ name: o, relation: "" })),
      short_description: a.description,
      statements: [
        ...(a.artist_statement ? [{ type: "artist", text: a.artist_statement }] : []),
        ...(a.curatorial_statement ? [{ type: "curatorial", text: a.curatorial_statement }] : []),
      ],
      rights: { holder: a.rights_holder, permitted_uses: a.permitted_uses },
      missing: a.missing,
      context: a.context || [],
      artist_bio: a.artist_bio || "",
      artist_bio_sources: a.artist_bio_sources || [],
      media: a.media || [],
      reading_eligible: a.reading_eligible !== false,
      reading_ineligible_reason: a.reading_ineligible_reason || "",
      description_lang: a.description_lang || "en",
    };
  },

  graph: async () => (await catalogue()).graph,

  // All connections of one node, grouped by the type of the connected node.
  connections: async (nodeId) => {
    const c = await catalogue();
    const byId = {};
    c.graph.nodes.forEach((n) => (byId[n.id] = n));
    const node = byId[nodeId];
    if (!node) return null;
    const groups = {};
    const seen = new Set();
    for (const e of c.graph.edges) {
      let otherId = null, rel = e.label, dir = "out";
      if (e.from === nodeId) { otherId = e.to; dir = "out"; }
      else if (e.to === nodeId) { otherId = e.from; dir = "in"; }
      if (!otherId) continue;
      const o = byId[otherId];
      if (!o) continue;
      const key = otherId + "|" + rel + "|" + dir;
      if (seen.has(key)) continue;
      seen.add(key);
      (groups[o.type] ||= []).push({
        id: o.id, label: o.label, color: o.color, rel, dir,
        role: e.role || "", role_label: e.role_label || "",
        relation: e.relation || "", stype: e.stype || "",
        otherType: o.type,
        isArtwork: o.type === "Artwork",
        meaning: relationMeaning(node, o, e, dir),
      });
    }
    return { node, groups };
  },

  artworkGraph: async (id, radius = 1) => {
    const c = await catalogue();
    const ids = new Set([id]);
    for (const e of c.graph.edges) {
      if (e.from === id) ids.add(e.to);
      if (e.to === id) ids.add(e.from);
    }
    if (radius >= 2) {
      const first = new Set(ids);
      for (const e of c.graph.edges) {
        if (first.has(e.from)) ids.add(e.to);
        if (first.has(e.to)) ids.add(e.from);
      }
    }
    return {
      nodes: c.graph.nodes.filter((n) => ids.has(n.id)),
      edges: c.graph.edges.filter((e) => ids.has(e.from) && ids.has(e.to)),
    };
  },

  search: async (q) => {
    const c = await catalogue();
    const terms = norm(q).split(/\s+/).filter(Boolean);
    const scored = c.artworks
      .map((a) => {
        const hay = norm(
          [a.title, (a.artists || []).join(" "), a.description, a.technique, a.country]
            .join(" ")
        );
        const score = terms.reduce((s, t) => s + (hay.includes(t) ? 1 : 0), 0);
        const snippet = a.description ? a.description.slice(0, 160) : a.technique;
        return { artwork_id: a.id, title: a.title, score, text: snippet, new_artwork: true };
      })
      .filter((r) => r.score > 0)
      .sort((x, y) => y.score - x.score)
      .slice(0, 30);
    return { query: q, results: scored };
  },

  lenses: async () => (await catalogue()).lenses,

  // The single "Critical reading" for an artwork (9 cells + control checks).
  criticalReading: async (id) => {
    const c = await catalogue();
    return (c.critical || {})[id] || null;
  },

  // Upload is backend-only; disabled in the static build.
  upload: async () => {
    throw new Error("Upload requires the backend; not available on the static site.");
  },
};
