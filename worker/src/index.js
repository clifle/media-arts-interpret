// Cloudflare Worker for media-arts-interpret.
//
// It is the ONLY component that holds a GitHub write token, kept as a Worker
// secret (never shipped to the browser, never in the repo, never in the static
// site). Two jobs:
//
//   POST /feedback   -> commit a feedback file under feedback/ and email the owner
//   POST /output     -> commit a generated critical-reading text under
//                       critical-reading-output/ (date/hour + LLM version)
//
// The GitHub Pages site stays fully static; this runs on Cloudflare's edge and
// is reached only via fetch() from the site. The token is scoped (fine-grained,
// contents:write) to a single repo, so the blast radius is limited to committing
// files in that repo.
//
// Secrets (set with `wrangler secret put <NAME>`):
//   GH_TOKEN        fine-grained GitHub token, Contents: Read and write, this repo only
//   OWNER_EMAIL     where notifications are sent
//   RESEND_API_KEY  (optional) email provider key; if absent, email is skipped
//
// Vars (in wrangler.toml):
//   REPO            e.g. "clifle/media-arts-interpret"
//   BRANCH          e.g. "main"
//   ALLOW_ORIGIN    e.g. "https://clifle.github.io"

const MAX_BODY = 60 * 1024; // 60 KB cap per submission (anti-abuse)

function cors(env) {
  return {
    "Access-Control-Allow-Origin": env.ALLOW_ORIGIN || "*",
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    "Access-Control-Max-Age": "86400",
  };
}

function json(body, status, env) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json", ...cors(env) },
  });
}

function slug(s) {
  return (s || "untitled")
    .toLowerCase()
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 60) || "untitled";
}

// Commit a UTF-8 text file to the repo via the GitHub contents API.
async function commitFile(env, path, content, message) {
  const url = `https://api.github.com/repos/${env.REPO}/contents/${encodeURIComponent(path).replace(/%2F/g, "/")}`;
  // base64-encode UTF-8 safely
  const b64 = btoa(String.fromCharCode(...new TextEncoder().encode(content)));
  const r = await fetch(url, {
    method: "PUT",
    headers: {
      Authorization: `Bearer ${env.GH_TOKEN}`,
      "User-Agent": "media-arts-interpret-worker",
      Accept: "application/vnd.github+json",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ message, content: b64, branch: env.BRANCH || "main" }),
  });
  if (!r.ok) {
    const t = await r.text();
    throw new Error(`GitHub ${r.status}: ${t.slice(0, 300)}`);
  }
  return r.json();
}

async function notify(env, subject, text) {
  if (!env.RESEND_API_KEY || !env.OWNER_EMAIL) return; // email optional
  try {
    await fetch("https://api.resend.com/emails", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${env.RESEND_API_KEY}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        from: "media-arts-interpret <onboarding@resend.dev>",
        to: [env.OWNER_EMAIL],
        subject,
        text,
      }),
    });
  } catch (_) {
    /* non-fatal: the file is already committed */
  }
}

export default {
  async fetch(request, env) {
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: cors(env) });
    }
    if (request.method !== "POST") {
      return json({ error: "POST only" }, 405, env);
    }

    const url = new URL(request.url);
    const route = url.pathname.replace(/\/+$/, "");

    let body;
    try {
      const raw = await request.text();
      if (raw.length > MAX_BODY) return json({ error: "too large" }, 413, env);
      body = JSON.parse(raw || "{}");
    } catch (_) {
      return json({ error: "bad json" }, 400, env);
    }

    // Anti-spam: honeypot field must be empty; a human took > 2s on the page.
    if (body.hp) return json({ ok: true }, 200, env); // silently drop bots
    if (typeof body.elapsed === "number" && body.elapsed < 2000) {
      return json({ ok: true }, 200, env);
    }

    const now = new Date();
    const stamp = now.toISOString().replace(/[:]/g, "-").replace(/\..+/, "") + "Z";

    try {
      if (route.endsWith("/feedback")) {
        const where = String(body.context || "general").slice(0, 120);
        const rating = String(body.rating || "").slice(0, 20);
        const text = String(body.message || "").slice(0, 8000);
        if (!text.trim()) return json({ error: "empty" }, 400, env);
        const path = `feedback/${stamp}__${slug(where)}.md`;
        const md =
          `# Feedback\n\n` +
          `- **When:** ${now.toISOString()}\n` +
          `- **Where:** ${where}\n` +
          `- **Rating:** ${rating || "—"}\n` +
          `- **Page:** ${String(body.page || "").slice(0, 300)}\n\n` +
          `## Message\n\n${text}\n`;
        await commitFile(env, path, md, `feedback: ${where} (${stamp})`);
        await notify(
          env,
          `New feedback — ${where}`,
          `Rating: ${rating || "—"}\nPage: ${body.page || ""}\n\n${text}\n\nCommitted: ${path}`
        );
        return json({ ok: true, path }, 200, env);
      }

      if (route.endsWith("/output")) {
        const title = String(body.title || "untitled").slice(0, 160);
        const kind = String(body.kind || "critical-reading").slice(0, 60);
        const model = String(body.model || "unknown-model").slice(0, 60);
        const text = String(body.text || "").slice(0, 40000);
        if (!text.trim()) return json({ error: "empty" }, 400, env);
        const path = `critical-reading-output/${stamp}__${slug(kind)}__${slug(title)}.md`;
        const md =
          `# ${title}\n\n` +
          `- **Kind:** ${kind}\n` +
          `- **Artwork:** ${title}\n` +
          `- **Date/time (UTC):** ${now.toISOString()}\n` +
          `- **LLM model:** ${model}\n` +
          `- **Source page:** ${String(body.page || "").slice(0, 300)}\n\n` +
          `---\n\n${text}\n`;
        await commitFile(env, path, md, `output: ${kind} — ${title} (${stamp})`);
        await notify(
          env,
          `New generated text — ${kind}: ${title}`,
          `Model: ${model}\nArtwork: ${title}\n\nCommitted: ${path}`
        );
        return json({ ok: true, path }, 200, env);
      }

      return json({ error: "unknown route" }, 404, env);
    } catch (e) {
      return json({ error: String(e.message || e).slice(0, 300) }, 502, env);
    }
  },
};
