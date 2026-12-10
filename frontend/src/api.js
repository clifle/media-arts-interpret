// Thin API client for the FastAPI backend.
const base = "/api";

async function get(path) {
  const r = await fetch(base + path);
  if (!r.ok) throw new Error(`${r.status} ${path}`);
  return r.json();
}

export const api = {
  health: () => get("/health"),
  artworks: () => get("/artworks"),
  artwork: (id) => get(`/artworks/${id}`),
  graph: () => get("/graph"),
  artworkGraph: (id, radius = 1) => get(`/artworks/${id}/graph?radius=${radius}`),
  search: (q, topK = 10) => get(`/search?q=${encodeURIComponent(q)}&top_k=${topK}`),
  lenses: () => get("/lenses"),
  lensPages: (id) => get(`/artworks/${id}/lenses`),
  lensPage: (id, lensId) => get(`/artworks/${id}/lenses/${lensId}`),
  upload: async (file) => {
    const fd = new FormData();
    fd.append("file", file);
    const r = await fetch(base + "/upload", { method: "POST", body: fd });
    if (!r.ok) throw new Error(`upload failed: ${r.status}`);
    return r.json();
  },
};
