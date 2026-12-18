// Deterministic generative cover for each artwork (no external images needed).
// Produces a stable gradient from the artwork id so cards look intentional.

function hash(str) {
  let h = 2166136261;
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

const PALETTES = [
  ["#ff5a3c", "#7a1f2b"],
  ["#7dd3c0", "#1f4b47"],
  ["#f2c14e", "#7a4a12"],
  ["#8a7cff", "#2a2360"],
  ["#ff8fab", "#5a1f3a"],
  ["#4cc9f0", "#143b57"],
  ["#b5e48c", "#2d5016"],
  ["#e07a5f", "#3d1f17"],
];

// Resolve an image reference to a loadable URL. Local images (downloaded into
// the build, e.g. "img/abc.jpg") must be prefixed with Vite's BASE_URL so they
// resolve under /media-arts-interpret/; absolute http(s) URLs pass through.
export function imgUrl(u) {
  if (!u) return "";
  if (/^https?:\/\//i.test(u)) return u;
  const base = import.meta.env.BASE_URL || "/";
  return base.replace(/\/$/, "") + "/" + u.replace(/^\//, "");
}

export const Thumb = {
  css(id) {
    const h = hash(id || "x");
    const [a, b] = PALETTES[h % PALETTES.length];
    const angle = h % 360;
    const x = 20 + (h % 60);
    const y = 20 + ((h >> 3) % 60);
    return `radial-gradient(120% 120% at ${x}% ${y}%, ${a} 0%, ${b} 70%, #0e0e12 140%), linear-gradient(${angle}deg, ${a}, ${b})`;
  },
};
