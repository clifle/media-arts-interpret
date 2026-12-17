// Bundle the built SPA (JS + CSS + catalogue data) into a single index.html,
// then password-encrypt it with PageCrypt so the whole site needs a password.
//
// Why inline everything: PageCrypt can only protect a single HTML file. A normal
// SPA fetches its JS and the 6MB catalogue.json separately, which would stay
// public. So we inline the JS/CSS and embed the catalogue as a global the app
// reads instead of fetching, producing ONE self-contained file to encrypt.
//
// Usage: node scripts/bundle-and-encrypt.mjs <distDir> <password>

import { readFileSync, writeFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { encryptHTML } from "pagecrypt";

const dist = process.argv[2] || "dist";
const password = process.argv[3];
if (!password) {
  console.error("No password provided — leaving the site unencrypted.");
  process.exit(0);
}

const assetsDir = join(dist, "assets");
const files = readdirSync(assetsDir);
const jsFile = files.find((f) => f.endsWith(".js"));
const cssFile = files.find((f) => f.endsWith(".css"));

const js = readFileSync(join(assetsDir, jsFile), "utf8");
const css = cssFile ? readFileSync(join(assetsDir, cssFile), "utf8") : "";
const catalogue = readFileSync(join(dist, "catalogue.json"), "utf8");

let html = readFileSync(join(dist, "index.html"), "utf8");

// Remove the external <script> and <link> that point to the hashed assets.
html = html.replace(/<script[^>]*src="[^"]*assets\/[^"]*"[^>]*><\/script>/g, "");
html = html.replace(/<link[^>]*href="[^"]*assets\/[^"]*"[^>]*>/g, "");

// Inject: the catalogue as a preloaded global, the CSS inline, the JS inline.
const inject = `
<style>${css}</style>
<script>window.__CATALOGUE__ = ${catalogue};</script>
<script type="module">${js}</script>
`;
html = html.replace("</body>", `${inject}\n</body>`);

const encrypted = await encryptHTML(html, password);
writeFileSync(join(dist, "index.html"), encrypted, "utf8");

// Remove the now-inlined public assets so nothing is served unprotected.
for (const f of files) {
  try { writeFileSync(join(assetsDir, f), ""); } catch {}
}
try { writeFileSync(join(dist, "catalogue.json"), ""); } catch {}

console.log("Encrypted index.html with PageCrypt; inlined assets emptied.");
