// Client for the submission Worker (see /worker). It POSTs feedback and saved
// generated-text to the Worker, which commits them into the repo and emails the
// owner. The Worker URL is injected at build time as VITE_SUBMIT_API; when it is
// not set, submission is disabled and the UI hides the relevant controls.

const API = import.meta.env.VITE_SUBMIT_API || "";

export function submitEnabled() {
  return !!API;
}

// Time the page was loaded, used for a light bot check (Worker rejects < 2s).
const LOADED_AT = Date.now();

async function post(path, payload) {
  if (!API) throw new Error("submission is not configured");
  const r = await fetch(API.replace(/\/+$/, "") + path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      ...payload,
      elapsed: Date.now() - LOADED_AT,
      hp: "", // honeypot stays empty for real users
      page: typeof location !== "undefined" ? location.href : "",
    }),
  });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.error || `HTTP ${r.status}`);
  return data;
}

// Send a piece of feedback. context = what it concerns (e.g. "artwork: X —
// critical reading"), rating optional ("up"/"down"/number), message required.
export function sendFeedback({ context, rating, message }) {
  return post("/feedback", { context, rating, message });
}

// Persist a generated text into critical-reading-output/ with the LLM version.
export function saveOutput({ title, kind, model, text }) {
  return post("/output", { title, kind, model, text });
}
