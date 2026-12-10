import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// For GitHub Pages the site is served under /media-arts-interpret/.
// Set base to "/" for root hosting (Render/Netlify) via BASE=/ env if needed.
const base = process.env.VITE_BASE || "/media-arts-interpret/";

export default defineConfig({
  base,
  define: {
    // Stable per-build cache-buster for catalogue.json fetches.
    "import.meta.env.VITE_BUILD": JSON.stringify(String(Date.now())),
  },
  plugins: [react()],
  server: {
    port: 5173,
    // Dev proxy only used if you run the backend locally (VITE_BASE=/).
    proxy: { "/api": { target: "http://localhost:8000", changeOrigin: true } },
  },
});
