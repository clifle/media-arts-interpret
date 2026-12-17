import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { createHash } from "node:crypto";

// For GitHub Pages the site is served under /media-arts-interpret/.
// Set VITE_BASE=/ for root hosting.
const base = process.env.VITE_BASE || "/media-arts-interpret/";

// Optional password gate: if SITE_PASSWORD is set at build time, bake its
// SHA-256 hash into the bundle (never the plaintext). The app requires the
// password before showing anything. Empty hash = no gate (public site).
const pw = process.env.SITE_PASSWORD || "";
const pwHash = pw ? createHash("sha256").update(pw).digest("hex") : "";

export default defineConfig({
  base,
  define: {
    "import.meta.env.VITE_BUILD": JSON.stringify(String(Date.now())),
    "import.meta.env.VITE_PW_HASH": JSON.stringify(pwHash),
  },
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { "/api": { target: "http://localhost:8000", changeOrigin: true } },
  },
});
